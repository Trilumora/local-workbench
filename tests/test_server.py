from http.client import HTTPConnection
from pathlib import Path
from threading import Thread
import json
import tempfile
import unittest
from unittest.mock import patch

import server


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
                    self.assertEqual(info['pins'], {'dir': [], 'app': []})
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
