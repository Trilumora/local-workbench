import os
import stat
import subprocess
import tempfile
import unittest
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from unittest.mock import patch

from workspace import Workspace


class WorkTests(unittest.TestCase):
    def setUp(self):
        d = tempfile.TemporaryDirectory(dir=Path(__file__).parent)
        self.addCleanup(d.cleanup)
        self.root = Path(d.name)
        self.home = self.root / '日常资料'
        self.home.mkdir()
        self.source = self.home / '报价明细.txt'
        self.source.write_bytes(b'first version')
        self.ws = Workspace(self.root / '面板', [self.root], [self.home], [self.home])

    def test_copy_never_overwrites(self):
        ts = self.source.stat().st_mtime_ns
        with ThreadPoolExecutor(4) as t:
            copies = list(t.map(lambda _: self.ws.copy(self.source), range(4)))
        self.assertEqual(len(set(copies)), 4)
        self.assertEqual(self.source.stat().st_mtime_ns, ts)
        for p in copies:
            self.assertEqual(p.read_bytes(), b'first version')
            self.assertTrue(p.is_relative_to(self.ws.output))

    def test_copy_preserves_windows_download_zone(self):
        zone = '[ZoneTransfer]\nZoneId=3\n'
        Path(str(self.source)+':Zone.Identifier').write_text(zone)
        target = self.ws.copy(self.source)
        self.assertEqual(Path(str(target)+':Zone.Identifier').read_text(), zone)

    def test_copy_is_editable_if_original_is_readonly(self):
        self.source.chmod(stat.S_IREAD)
        target = self.ws.copy(self.source)
        self.assertTrue(self.source.stat().st_file_attributes & stat.FILE_ATTRIBUTE_READONLY)
        self.assertFalse(target.stat().st_file_attributes & stat.FILE_ATTRIBUTE_READONLY)
        target.write_bytes(b'edited')
        self.assertEqual(self.source.read_bytes(), b'first version')

    def test_office_creates_valid_new_files(self):
        import docx, openpyxl, pptx
        a = self.ws.create('docx', '会议纪要')
        b = self.ws.create('docx', '会议纪要.docx')
        self.assertNotEqual(a, b)
        self.assertEqual(docx.Document(a).paragraphs[0].text, '会议纪要')
        sheet = openpyxl.load_workbook(self.ws.create('xlsx', '跟进台账'))
        self.assertIn('负责人', [c.value for c in sheet.active[1]])
        sheet.close()
        slides = pptx.Presentation(self.ws.create('pptx', '月度总结')).slides
        self.assertEqual(slides[0].shapes.title.text, '月度总结')
        self.assertGreaterEqual(len(slides), 3)
        for slide in slides:
            head=slide.shapes.title
            body=slide.placeholders[1]
            self.assertGreater(body.top,head.top+head.height)
            self.assertLessEqual(body.top+body.height,7.5*914400)
        self.assertTrue(self.ws.create('project', '测试项目').is_dir())

    def test_bad_inputs(self):
        for name in ('', '..', 'AUX', 'COM2.txt', 'NUL ', '../abc', 'doc:meta', r'D:\dir', '.git', 'test?'):
            with self.subTest(name=name), self.assertRaises(ValueError):
                self.ws.create('project', name)
        with self.assertRaises(ValueError):
            self.ws.create('exe', '项目')
        for p in (self.home.parent.parent, self.home / '..' / self.source.name, Path('abc'), Path(r'\\server\share')):
            with self.assertRaises(ValueError):
                self.ws.checked(p)

    def test_new_items_cannot_have_a_hidden_office_prefix(self):
        for kind in ('project', 'docx', 'xlsx', 'pptx'):
            with self.subTest(kind=kind), self.assertRaises(ValueError):
                self.ws.create(kind, '  ~$临时文件')
        self.assertFalse(list(self.ws.dev.iterdir()))
        self.assertFalse(list(self.ws.output.iterdir()))

    def test_search_does_not_open_new_directories_after_deadline(self):
        with patch('workspace.time.monotonic', return_value=10), patch.object(self.ws, 'folder', wraps=self.ws.folder) as opened:
            result = self.ws._walk([self.home], seconds=0)
            opened.assert_not_called()
        self.assertEqual(result, {'items': [], 'partial': True})

    def test_hidden_entries_also_count_toward_search_time(self):
        hidden = self.home / '测试'
        hidden.mkdir()
        for i in range(5):
            (hidden / f'.test{i}').touch()
        with patch('workspace.time.monotonic', side_effect=[0, 0, 0, 10, 10]):
            self.assertEqual(self.ws._walk([hidden], seconds=1), {'items': [], 'partial': True})

    def test_directory_junction_excluded(self):
        junction = self.home / '外接目录'
        other = self.root / '另一位置'
        other.mkdir()
        subprocess.run(['cmd.exe', '/d', '/c', 'mklink', '/j', str(junction), str(other)], check=True, capture_output=True)
        with self.assertRaises(ValueError):
            self.ws.checked(junction)
        self.assertNotIn(str(junction), [e['path'] for e in self.ws.listing(self.home)['items']])

    def test_all_projects_across_disks_and_nested_directories_without_cutoff(self):
        outer = self.root / '其他位置' / '开发' / '同名'
        second = self.root / '另一盘'
        expected = set()
        for p, marker in [(outer, '.git'), (second / '同名', 'demo.slnx'),
                          (outer / 'api', 'POM.XML'), (outer / 'uni_modules' / '地图', 'package.json'),
                          (outer / '独立仓库', '.git'), (self.home / '游戏', 'project.godot')]:
            p.mkdir(parents=True)
            (p / marker).touch()
            expected.add(str(p))
        for i in range(110):
            child = outer / 'packages' / f'包{i}'
            child.mkdir(parents=True)
            (child / 'package.json').touch()
            expected.add(str(child))
        blank = self.ws.create('project', '空目录')
        expected.add(str(blank))
        self.ws.drives = [self.home, self.root / '其他位置', second, self.ws.base, second]
        rows = self.ws.projects()
        self.assertCountEqual([r['path'] for r in rows], expected)
        by_path = {Path(r['path']): r for r in rows}
        self.assertEqual(by_path[blank]['tags'], ['新建目录'])
        self.assertEqual(by_path[outer / '独立仓库']['role'], '主项目')
        self.assertEqual(by_path[outer / 'api']['role'], '子项目')
        self.assertIn('Maven', by_path[outer / 'api']['tags'])
        self.assertEqual(by_path[outer / 'uni_modules' / '地图']['role'], '组件')
        self.assertEqual(rows[0]['role'], '主项目')

    def test_project_scan_ignores_private_and_generated_folders_without_following_links(self):
        keep = self.root / '资料' / '源代码'
        keep.mkdir(parents=True)
        (keep / '.git').mkdir()
        (keep / 'pyproject.toml').touch()
        (keep / 'requirements.txt').touch()
        folders = [self.ws.data, self.ws.internal, keep / '.git', keep / '.temp', keep / 'node_modules',
                   keep / 'unpackage', keep / 'dist', keep / 'target', keep / 'venv', keep / 'vendor']
        for folder in folders:
            folder.mkdir(exist_ok=True)
            (folder / 'package.json').touch()
        alias = self.home / '链接'
        subprocess.run(['cmd.exe', '/d', '/c', 'mklink', '/j', str(alias), str(keep)], check=True, capture_output=True)
        rows = self.ws.projects()
        self.assertEqual([r['path'] for r in rows], [str(keep)])
        self.assertCountEqual(rows[0]['tags'], ['Python', 'Git'])

    def test_project_scan_continues_past_errors_and_user_level_package(self):
        (self.home / 'package.json').touch()
        page = self.home / '桌面' / '页面'
        page.mkdir(parents=True)
        (page / 'index.html').touch()
        (page / 'site.js').touch()
        (self.root / '不可访问').mkdir()
        scan = os.scandir
        def guarded(p):
            if Path(p).name == '不可访问':
                raise PermissionError
            return scan(p)
        progress = []
        with patch('workspace.os.scandir', side_effect=guarded), patch('workspace.Path.home', return_value=self.home):
            rows = self.ws.projects(progress=lambda *args: progress.append(args))
        self.assertEqual([(r['path'], r['role']) for r in rows], [(str(page), '主项目')])
        self.assertEqual(progress[-1][1:], (1, 1))

    def test_dont_count_installed_assets_or_vue_source_as_separate_projects(self):
        for name in ['WeGameApps/installed', 'msys64/usr/share', 'msys64/mingw64/lib', 'msys64/home/dev']:
            folder = self.root / name
            folder.mkdir(parents=True)
            (folder / 'main.py').touch()
        (self.home / 'package.json').touch()
        (self.home / 'src').mkdir()
        (self.home / 'src/App.vue').touch()
        projects = self.ws.projects()
        self.assertCountEqual([p['path'] for p in projects], [str(self.home), str(self.root / 'msys64/home/dev')])

    def test_module_cache_and_container_repositories_do_not_create_or_demote_projects(self):
        module = self.home / 'go' / 'pkg' / 'mod' / 'github.com' / 'x' / 'lib@v1.2.3'
        module.mkdir(parents=True)
        (module / 'go.mod').touch()
        server = self.home / '应用' / '服务端'
        server.mkdir(parents=True)
        (server / 'pom.xml').touch()
        (server / 'go.mod').touch()
        unity = self.root / 'Unity' / 'Sample'
        (unity / 'ProjectSettings').mkdir(parents=True)
        (unity / 'ProjectSettings' / 'ProjectVersion.txt').write_text('m_EditorVersion: 2022.3.0f1')
        (self.root / 'ProjectSettings').mkdir()
        (self.root / '.git').mkdir()
        (self.home / '.git').mkdir()
        with patch('workspace.Path.home', return_value=self.home):
            rows = self.ws.projects()
        found = {Path(r['path']): r for r in rows}
        self.assertCountEqual(found, [server, unity])
        self.assertEqual([found[server]['role'], found[unity]['role']], ['主项目', '主项目'])
        self.assertCountEqual(found[server]['tags'], ['Go', 'Maven'])
        self.assertEqual(found[unity]['tags'], ['Unity'])

    def test_folder_named_like_module_cache_outside_go_path_is_still_scanned(self):
        project = self.root / 'go' / 'services' / 'mod'
        project.mkdir(parents=True)
        (project / 'go.mod').touch()
        self.assertEqual([r['path'] for r in self.ws.projects()], [str(project)])

    def test_project_pins_extend_favorites_without_breaking_older_files(self):
        self.ws.data.joinpath('收藏.json').write_text('{"dir":[],"app":["word"]}', encoding='utf-8')
        self.assertEqual(self.ws.pins(), dict(dir=[], app=['word'], project=[]))
        project = self.home / '小程序'
        project.mkdir()
        self.ws.pin('project', str(project), True)
        self.ws.pin('project', str(project).upper(), True)
        # Each kind keeps its own list; pinning a project must not touch the other two.
        self.assertEqual(self.ws.pins(), dict(dir=[], app=['word'], project=[str(project)]))
        self.assertEqual(self.ws.pins()['project'], [str(project)])
        self.ws.pin('project', str(project), False)
        self.assertEqual(self.ws.pins()['project'], [])
        for bad in (str(self.source), str(self.ws.data), str(self.root / '不存在')):
            with self.assertRaises((ValueError, FileNotFoundError)):
                self.ws.pin('project', bad, True)

    def test_remembered_developer_tool_is_kept_per_project_and_survives_a_damaged_file(self):
        self.assertEqual(self.ws.ide_memory(), {})
        self.ws.remember_ide(str(self.home), 'idea')
        self.assertEqual(self.ws.ide_memory(), {str(self.home).casefold(): 'idea'})
        self.ws.data.joinpath('打开方式.json').write_text('{', encoding='utf-8')
        self.assertEqual(self.ws.ide_memory(), {})
        with self.assertRaises(ValueError):
            self.ws.remember_ide(str(self.home), 'not a tool')

    def test_scenes_are_validated_persisted_and_bounded(self):
        self.assertEqual(self.ws.scenes(), [])
        steps = [dict(type='app', value='weixin'), dict(type='folder', value=str(self.home))]
        self.ws.save_scene('上班', steps)
        self.ws.save_scene('下班', [dict(type='folder', value=str(self.ws.output))])
        self.assertEqual([s['name'] for s in self.ws.scenes()], ['上班', '下班'])
        self.assertEqual(self.ws.scenes()[0]['steps'], steps)
        for name, bad in [('', steps), ('x' * 31, steps), ('a\nb', steps), ('   ', steps), ('ok', 'nope'), ('ok', [dict(type='shell', value='x')]),
                          ('ok', [dict(type='folder', value=str(self.ws.data))]), ('ok', [dict(type='app', value='x' * 81)]), ('ok', steps * 7)]:
            with self.subTest(name=name), self.assertRaises(ValueError):
                self.ws.save_scene(name, bad)
        self.ws.save_scene('8:30 早会', steps)
        self.assertIn('8:30 早会', [s['name'] for s in self.ws.scenes()])
        self.ws.delete_scene('8:30 早会')
        with self.assertRaises(ValueError):
            self.ws.save_scene('上班', steps)
        self.ws.save_scene('工作日', [dict(type='folder', value=str(self.ws.dev))], previous='上班')
        self.assertEqual([s['name'] for s in self.ws.scenes()], ['工作日', '下班'])
        self.ws.delete_scene('下班')
        self.assertEqual([s['name'] for s in self.ws.scenes()], ['工作日'])
        with self.assertRaises(ValueError):
            self.ws.delete_scene('没有')
        self.ws.data.joinpath('场景.json').write_text('{', encoding='utf-8')
        with self.assertRaises(ValueError):
            self.ws.scenes()

    def test_failed_writes_leave_no_temporary_file_behind(self):
        before = {p.name for p in self.ws.data.iterdir()}
        self.ws.pin('dir', str(self.home), True)
        # A lone surrogate cannot be encoded, so the write fails half way.
        with self.assertRaises(ValueError):
            self.ws.pin('app', '\ud800', True)
        self.assertEqual({p.name for p in self.ws.data.iterdir()} - before, {'收藏.json'})
        self.assertEqual(self.ws.pins(), dict(dir=[str(self.home)], app=[], project=[]))

    def test_metadata_search_recents_and_projects(self):
        project = self.home / '小程序'
        project.mkdir()
        (project / 'package.json').write_text('{}')
        (project / '报价单.xlsx').touch()
        (project / '.env').touch()
        (project / '~$报价单.xlsx').touch()
        names = [e['name'] for e in self.ws.search('报价')['items']]
        self.assertCountEqual(names, ['报价明细.txt', '报价单.xlsx'])
        self.assertEqual(len(self.ws.search('报价', project)['items']), 1)
        self.assertEqual(len(self.ws.recent()['items']), 2)
        self.assertIn('小程序', [p['name'] for p in self.ws.projects()])
        self.assertNotIn('.env', [e['name'] for e in self.ws.listing(project)['items']])
        self.assertFalse(self.ws.search('不存在')['items'])
        self.assertTrue(self.ws.search('报价', limit=1)['partial'])

    def test_pin_and_unpin(self):
        self.ws.pin('dir', str(self.home), True)
        self.ws.pin('dir', str(self.home), True)
        self.assertEqual(self.ws.pins()['dir'], [str(self.home)])
        self.ws.pin('dir', str(self.home), False)
        self.assertFalse(self.ws.pins()['dir'])
        with self.assertRaises(ValueError):
            self.ws.pin('dir', str(self.source), True)
