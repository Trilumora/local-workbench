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
