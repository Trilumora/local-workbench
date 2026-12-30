from http.client import HTTPConnection
from pathlib import Path
from threading import Event, Thread
import json
import shutil
import tempfile
import unittest
from unittest.mock import patch

import server
import machine
import pywintypes


class ServerTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temp = tempfile.TemporaryDirectory(dir=Path(__file__).parent)
        cls.app = server.make(Path(cls.temp.name), 0, drives=[Path(cls.temp.name)])
        cls.thread = Thread(target=cls.app.serve_forever, daemon=True)
        cls.thread.start()

    @classmethod
    def tearDownClass(cls):
        cls.app.shutdown()
        cls.app.server_close()
        cls.thread.join()
        cls.temp.cleanup()

    def call(self, endpoint, data=None, **extra):
        c = HTTPConnection(*self.app.server_address, timeout=12)
        headers = {'Origin': self.app.url, 'Content-Type': 'application/json', 'X-Workbench': '1', **extra}
        c.request('POST' if data is not None else 'GET', endpoint, json.dumps(data) if data is not None else None, headers)
        r = c.getresponse()
        body = r.read()
        c.close()
        return r.status, body

    def test_health_and_static(self):
        self.assertEqual(self.call('/health')[0], 200)
        self.assertEqual(self.call('/../server.py')[0], 404)
        self.assertEqual(self.call('/api/status')[0], 404)
        self.assertEqual(self.call('/health', Host='example.com')[0], 403)

    def test_same_origin_required(self):
        for headers in [{'Origin': 'https://example.com'}, {'X-Workbench': ''}, {'Content-Type': 'text/plain'}, {'Origin': ''}]:
            self.assertEqual(self.call('/api/status', {}, **headers)[0], 403)

    def test_read_only_info(self):
        status, data = self.call('/api/status', {})
        self.assertEqual(status, 200)
        self.assertTrue(json.loads(data)['memory']['total'])
        status, data = self.call('/api/start', {})
        self.assertEqual(status, 200)
        self.assertTrue(json.loads(data)['apps'])

    def test_invalid_action(self):
        for name, obj in [('other', {}), ('app', {'id':'unknown'}), ('folder', {'path':'..'}), ('new',{'kind':'project','name':'a:b'}), ('edit', {'path':str(Path(__file__))})]:
            self.assertEqual(self.call('/api/'+name, obj)[0], 400)

    def test_unreadable_pins_do_not_block_dashboard_or_get_replaced(self):
        path = self.app.ws.data / '收藏.json'
        self.addCleanup(path.unlink, missing_ok=True)
        for raw in (b'{', b'{"app":[]}', b'{"app":"word","dir":[]}', b'{"app":[1],"dir":[]}', b'\xff'):
            with self.subTest(raw=raw):
                path.write_bytes(raw)
                for action in ('start', 'refresh'):
                    code, data = self.call('/api/' + action, {})
                    self.assertEqual(code, 200)
                    info = json.loads(data)
                    self.assertTrue(info['apps'])
                    self.assertEqual(info['pins'], {'dir': [], 'app': [], 'project': []})
                    self.assertIn('收藏.json', info['pinWarning'])
                code, msg = self.call('/api/pin', {'kind':'dir','value':str(self.app.ws.output),'on':True})
                self.assertEqual(code, 400)
                self.assertIn('收藏.json', json.loads(msg)['error'])
                self.assertEqual(path.read_bytes(), raw)
        path.write_text('{"dir":[],"app":["word"]}', encoding='utf-8')
        recovered = json.loads(self.call('/api/refresh', {})[1])
        self.assertEqual(recovered['pins']['app'], ['word'])
        self.assertFalse(recovered.get('pinWarning'))

    def test_create_and_locate(self):
        status, data = self.call('/api/new', {'kind':'xlsx','name':'测试'})
        self.assertEqual(status, 200)
        p = Path(json.loads(data)['path'])
        self.assertTrue(p.is_file() and p.is_relative_to(self.temp.name))
        status, data = self.call('/api/list', {'path':str(p.parent)})
        self.assertEqual(status, 200)
        self.assertEqual(json.loads(data)['items'][0]['name'], '测试.xlsx')

    def test_reveal_registered_environment_tool_only(self):
        with patch('machine.reveal') as reveal:
            self.assertEqual(self.call('/api/tool', {'name':'Python'})[0], 200)
            self.assertEqual(reveal.call_args.args[0].name.lower(), 'python.exe')
            self.assertEqual(self.call('/api/tool', {'name':'random other name'})[0], 400)
            reveal.assert_called_once()

    def test_restricted_drives_are_kept_on_refresh(self):
        with patch.object(self.app.ws,'drives', [Path(self.temp.name)]):
            self.assertEqual(self.call('/api/refresh', {})[0], 200)
            self.assertEqual(self.app.ws.drives, [Path(self.temp.name)])

    def test_status_tracks_current_local_drives_in_normal_mode(self):
        original = self.app.ws.drives
        try:
            with patch.object(self.app, 'live_drives', True, create=True):
                status=self.app.apply('status',{})
                self.assertEqual(self.app.ws.drives, [Path(d['path']) for d in status['disks']])
        finally:
            self.app.ws.drives=original

    def test_all_apps_opens_windows_listing(self):
        with patch('machine.subprocess.Popen') as launch:
            self.assertEqual(self.call('/api/allApps', {})[0], 200)
            self.assertEqual(launch.call_args.args[0][-1],'shell:AppsFolder')

    def test_window_uses_workbench_url(self):
        with patch('machine.window') as window:
            self.assertEqual(self.call('/api/window', {})[0], 200)
            window.assert_called_once_with(self.app.url + '/')

    def test_project_scan_is_shared_does_not_block_and_refreshes_on_request(self):
        started, resume = Event(), Event()
        def blocked(*, drives, progress):
            self.assertEqual(list(drives), [Path(self.temp.name)])
            progress(512, 1, 1)
            started.set()
            resume.wait(5)
            return [dict(name='源代码', path='src', tags=['Git'], role='主项目')]
        with patch.object(self.app.ws, 'projects', side_effect=blocked) as scan:
            try:
                first = json.loads(self.call('/api/projects', {'refresh':True})[1])
                self.assertTrue(first['scanning'])
                self.assertTrue(started.wait(2))
                current = json.loads(self.call('/api/projects', {'refresh':True})[1])
                self.assertEqual(current['checked'], 512)
                self.assertEqual(current['skipped'], 1)
                self.assertEqual(current['found'], 1)
                self.assertEqual(self.call('/api/status', {})[0], 200)
                self.assertEqual(scan.call_count, 1)
                new = json.loads(self.call('/api/new', {'kind':'project', 'name':'新代码'})[1])
                self.assertIn(new['path'], [r['path'] for r in self.app.apply('projects', {})['projects']])
            finally:
                resume.set()
                self.app.project_index.worker.join(3)
            ready = self.app.apply('projects', {})
            self.assertFalse(ready['scanning'])
            self.assertCountEqual([r['name'] for r in ready['projects']], ['源代码', '新代码'])
            self.assertEqual(scan.call_count, 1)
            self.app.apply('projects', {'refresh':True})
            self.app.project_index.worker.join(3)
            self.assertEqual(scan.call_count, 2)

    def test_failed_scan_retains_previous_results_and_allows_retry(self):
        with patch.object(self.app.ws, 'projects', side_effect=[[{'name':'保留','path':'saved'}], OSError(), []]):
            for problem, count in [(False, 1), (True, 1), (False, 0)]:
                self.app.apply('projects', {'refresh':True})
                self.app.project_index.worker.join(3)
                result = self.app.apply('projects', {})
                self.assertFalse(result['scanning'])
                self.assertEqual(bool(result['scanError']), problem)
                self.assertEqual(len(result['projects']), count)

    def test_project_cache_follows_available_drives(self):
        with patch.object(self.app.ws, 'projects', return_value=[]) as scan:
            self.app.apply('projects', {'refresh':True})
            self.app.project_index.worker.join(3)
            with patch.object(self.app.ws, 'drives', [self.app.ws.dev]):
                self.app.apply('projects', {})
                self.app.project_index.worker.join(3)
                self.assertEqual(scan.call_count, 2)
                self.assertEqual(list(scan.call_args.kwargs['drives']), [self.app.ws.dev])

    def test_project_created_during_scan_is_not_duplicated_under_another_case(self):
        started, resume, created = Event(), Event(), []
        def blocked(*, drives, progress):
            started.set()
            resume.wait(5)
            return [dict(created[0], path=created[0]['path'].upper(), role='主项目', tags=['新建目录'])]
        with patch.object(self.app.ws, 'projects', side_effect=blocked):
            try:
                self.app.apply('projects', {'refresh':True})
                self.assertTrue(started.wait(2))
                created.append(self.app.apply('new', {'kind':'project', 'name':'CaseTest'}))
            finally:
                resume.set()
                self.app.project_index.worker.join(3)
        rows = self.app.apply('projects', {})['projects']
        self.assertCountEqual([r['path'] for r in rows], [created[0]['path']])
        self.assertEqual(rows[0]['tags'], ['新建目录'])

    def test_start_menu_apps_launch_by_listed_id_and_keep_internal_names_private(self):
        apps = {'excel': dict(id='excel', name='Excel', category='办公', path=self.temp.name + r'\EXCEL.EXE', appid=None, curated=True),
                '0a1b2c3d4e5f': dict(id='0a1b2c3d4e5f', name='QQ', category='沟通', path='', appid='QQ', curated=False)}
        png = b'\x89PNG\r\n\x1a\n'
        with patch.object(self.app, 'apps', apps), patch('machine.subprocess.Popen') as popen, patch('machine.app_icon', return_value=png) as app_icon:
            info = json.loads(self.call('/api/start', {})[1])
            self.assertEqual(info['apps'], [dict(id='excel', name='Excel', category='办公', curated=True),
                                            dict(id='0a1b2c3d4e5f', name='QQ', category='沟通', curated=False)])
            self.assertEqual(self.call('/api/app', {'id':'0a1b2c3d4e5f'})[0], 200)
            popen.assert_called_once_with([str(machine.WIN/'explorer.exe'), 'shell:AppsFolder\\QQ'])
            for unknown in ('QQ', 'C:\\Windows\\System32\\cmd.exe', ''):
                self.assertEqual(self.call('/api/app', {'id':unknown})[0], 400)
            self.assertEqual(self.call('/api/pin', {'kind':'app','value':'0a1b2c3d4e5f','on':True})[0], 200)
            status, body = self.call('/icon/0a1b2c3d4e5f')
            self.assertEqual((status, body), (200, png))
            app_icon.assert_called_once_with('QQ')
            self.assertEqual(self.call('/icon/QQ')[0], 404)

    def test_icon_route_survives_a_removed_app_and_reports_unreadable_entries(self):
        apps = {'gone': dict(id='gone', name='Gone', category='其他', path='', appid='Microsoft.Gone!App', curated=False)}
        svg = (server.WEB / 'mark.svg').read_bytes()
        with patch.object(self.app, 'apps', apps), patch('machine.app_icon', side_effect=pywintypes.com_error(-2147467259, 'gone', None, None)):
            status, body = self.call('/icon/gone')
            self.assertEqual((status, body), (200, svg))
            self.assertEqual(self.call('/icon/unknown')[0], 404)
            c = HTTPConnection(*self.app.server_address, timeout=12)
            c.request('GET', '/icon/gone', headers={'Host': self.app.url[7:]})
            cache = c.getresponse().getheader('Cache-Control')
            c.close()
            self.assertIn('max-age', cache)
        warning = '开始菜单里有 2 个条目无法读取，未列入。'
        with patch('machine.catalog', return_value=(apps, warning)):
            other = server.make(Path(self.temp.name) / 'other', 0, drives=[Path(self.temp.name)])
            try:
                self.assertEqual(other.apply('start', {})['appWarning'], warning)
                with patch('machine.catalog', return_value=(apps, '')):
                    self.assertEqual(other.apply('refresh', {})['appWarning'], '')
            finally:
                other.server_close()

    def test_project_pin_and_developer_tool_open_are_limited_to_listed_projects(self):
        project = self.temp.name + r'\源码'
        Path(project).mkdir()
        with patch.object(self.app.ws, 'projects', return_value=[dict(name='源码', path=project.upper(), tags=['Git'], role='主项目', folder=True)]):
            self.app.apply('projects', {'refresh': True})
            self.app.project_index.worker.join(3)
        self.assertEqual(self.call('/api/pin', {'kind': 'project', 'value': project, 'on': True})[0], 200)
        self.assertEqual(self.app.ws.pins()['project'], [project.upper()])
        self.assertEqual(self.call('/api/pin', {'kind': 'project', 'value': self.temp.name, 'on': True})[0], 400)
        self.assertEqual(self.call('/api/pin', {'kind': 'project', 'value': 'C:\\Windows', 'on': False})[0], 200)
        tools = [dict(id='idea', name='IntelliJ IDEA', path=r'C:\Tools\idea64.exe', kind='jetbrains'), dict(id='cursor', name='Cursor', path=r'C:\Tools\cursor.exe', kind='vscode')]
        with patch.object(self.app, 'ides', tools), patch('machine.open_project') as open_project:
            found = json.loads(self.call('/api/ideFor', {'path': project})[1])
            self.assertEqual((found['default'], [t['id'] for t in found['ides']]), ('idea', ['idea', 'cursor']))
            self.assertEqual(self.call('/api/ideOpen', {'path': project, 'ide': 'cursor'})[0], 200)
            open_project.assert_called_once_with(tools[1], project.upper())
            self.assertEqual(json.loads(self.call('/api/ideFor', {'path': project})[1])['remembered'], 'cursor')
            self.assertEqual(json.loads(self.call('/api/ideFor', {'path': project})[1])['default'], 'cursor')
            for bad in ({'path': self.temp.name, 'ide': 'cursor'}, {'path': project, 'ide': 'vscode'}, {'path': project, 'ide': r'C:\Windows\System32\cmd.exe'}, {'ide': 'cursor'}):
                with self.subTest(bad=bad), self.assertRaises((ValueError, KeyError)):
                    self.app.apply('ideOpen', bad)
            self.assertEqual(open_project.call_count, 1)
        self.assertEqual(self.app.ws.ide_memory(), {project.casefold(): 'cursor'})

    def test_scenes_are_saved_listed_run_and_deleted(self):
        steps = json.dumps([dict(type='app', value='excel'), dict(type='folder', value=str(self.app.ws.output))])
        self.assertEqual(self.call('/api/scenes', {})[0], 200)
        self.assertEqual([s['name'] for s in json.loads(self.call('/api/scenes', {})[1])['scenes']], [])
        self.assertEqual(self.call('/api/sceneSave', {'name': '上班', 'steps': steps})[0], 200)
        self.assertEqual(self.call('/api/sceneSave', {'name': '上班', 'steps': steps})[0], 400)
        self.assertEqual(self.call('/api/sceneSave', {'name': '坏', 'steps': 'not json'})[0], 400)
        self.assertEqual([s['name'] for s in json.loads(self.call('/api/start', {})[1])['scenes']], ['上班'])
        with patch('machine.launch') as launch, patch('server.os.startfile') as start:
            self.assertEqual(json.loads(self.call('/api/sceneRun', {'name': '上班'})[1]), {'ok': True, 'failed': [], 'name': '上班', 'count': 2})
            launch.assert_called_once()
            self.assertEqual(launch.call_args.args[1], 'excel')
            start.assert_called_once_with(str(self.app.ws.output))
        without_excel = {key: value for key, value in self.app.apps.items() if key != 'excel'}
        with patch.object(self.app, 'apps', without_excel), patch('machine.launch', side_effect=ValueError('找不到该应用')) as launch, patch('server.os.startfile') as start:
            result = json.loads(self.call('/api/sceneRun', {'name': '上班'})[1])
            self.assertEqual((result['ok'], len(result['failed'])), (False, 1))
            self.assertEqual(launch.call_args.args[0], without_excel)
            start.assert_called_once()
        self.assertEqual(self.call('/api/sceneRun', {'name': '没有'})[0], 400)
        folder_only = json.dumps([dict(type='folder', value=str(self.app.ws.output))])
        self.assertEqual(self.call('/api/sceneSave', {'name': '只开目录', 'steps': folder_only})[0], 200)
        with patch('server.os.startfile', side_effect=FileNotFoundError(2, 'missing')):
            result = json.loads(self.call('/api/sceneRun', {'name': '只开目录'})[1])
        self.assertEqual((result['ok'], result['failed'][0]['error']), (False, '目录不存在或已被移动'))
        self.assertEqual(self.call('/api/sceneDelete', {'name': '上班'})[0], 200)
        self.assertEqual(self.call('/api/sceneDelete', {'name': '上班'})[0], 400)

    def test_pasted_files_are_returned_only_from_allowed_locations(self):
        sample = self.app.ws.output / '说明.txt'
        sample.write_text('x', encoding='utf-8')
        hidden = Path(self.temp.name) / '.secret'
        hidden.write_text('x', encoding='utf-8')
        with patch('machine.clipboard_paths', return_value=[str(sample), str(hidden), str(self.app.ws.data), str(sample)]):
            result = json.loads(self.call('/api/clipFiles', {})[1])
        self.assertEqual([item['name'] for item in result['items']], ['说明.txt'])
        with patch('machine.clipboard_paths', side_effect=OSError('剪贴板正被其他程序占用')):
            self.assertEqual(self.call('/api/clipFiles', {})[0], 409)

    def test_pinned_projects_open_before_the_project_list_is_loaded(self):
        project = self.temp.name + r'\首页项目'
        Path(project).mkdir()
        with patch('machine.catalog', return_value=({}, '')):
            fresh = server.make(Path(self.temp.name) / 'fresh', 0, drives=[Path(self.temp.name)])
            try:
                fresh.ides = [dict(id='idea', name='IntelliJ IDEA', path=r'C:\Tools\idea64.exe', kind='jetbrains')]
                with self.assertRaises(ValueError):
                    fresh.apply('ideFor', {'path': project})
                fresh.ws.pin('project', project, True)
                found = fresh.apply('ideFor', {'path': project.upper()})
                self.assertEqual((found['default'], found['status']), ('idea', None))
                with patch('machine.open_project') as open_project, patch.object(fresh.ws, 'remember_ide', side_effect=ValueError('disk full')):
                    # The tool already started, so a failed note-taking must not turn into an error.
                    self.assertEqual(fresh.apply('ideOpen', {'path': project, 'ide': 'idea'}), {'ok': True})
                    open_project.assert_called_once_with(fresh.ides[0], project)
                self.assertEqual(fresh.apply('pin', {'kind': 'project', 'value': project, 'on': True})['project'], [project])
                shutil.rmtree(project)
                with self.assertRaises((ValueError, OSError)):
                    fresh.apply('ideFor', {'path': project})
            finally:
                fresh.server_close()

    def test_clipboard_report_counts_what_was_copied_and_skips_vanished_files(self):
        sample = self.app.ws.output / '说明.txt'
        sample.write_text('x', encoding='utf-8')
        missing = self.app.ws.output / '已消失.txt'
        with patch('machine.clipboard_paths', return_value=[str(sample), str(missing), str(self.app.ws.data)]):
            result = json.loads(self.call('/api/clipFiles', {})[1])
        self.assertEqual((result['total'], [item['name'] for item in result['items']]), (3, ['说明.txt']))
