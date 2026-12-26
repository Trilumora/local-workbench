from http.client import HTTPConnection
from pathlib import Path
from threading import Thread
import json
import tempfile
import unittest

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

    def test_create_and_locate(self):
        status, data = self.call('/api/new', {'kind':'xlsx','name':'测试'})
        self.assertEqual(status, 200)
        p = Path(json.loads(data)['path'])
        self.assertTrue(p.is_file() and p.is_relative_to(self.temp.name))
        status, data = self.call('/api/list', {'path':str(p.parent)})
        self.assertEqual(status, 200)
        self.assertEqual(json.loads(data)['items'][0]['name'], '测试.xlsx')
