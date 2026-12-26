import unittest
from pathlib import Path
from unittest.mock import patch

import machine


class MachineTests(unittest.TestCase):
    def test_icon_present_when_shell_returns_no_handle_on_first_paint(self):
        with patch('machine.shell.SHGetFileInfo', return_value=(0, (0, 0, '', ''))):
            raw=machine.icon.__wrapped__(machine.catalog()['word']['path'])
        self.assertTrue(raw.startswith(b'\x89PNG'))

    def test_real_metrics(self):
        sampler = machine.Monitor()
        m = sampler.sample()
        self.assertTrue(0 <= m['memory']['percent'] <= 100)
        self.assertTrue(0 <= m['cpu'] <= 100)
        self.assertTrue(m['disks'][0]['total'] > m['disks'][0]['free'] > 0)
        self.assertGreaterEqual(m['net']['down'], 0)
        self.assertTrue(m['processes'])
        self.assertTrue(sampler.sample()['history']['cpu'])
        self.assertTrue(machine.device()['cpu'])

    def test_dev_environment_detected(self):
        env = {item['name']: item for item in machine.environment()}
        for key in ['Python', 'Git', 'Node.js', 'Java']:
            self.assertTrue(Path(env[key]['path']).is_file())
            self.assertTrue(env[key]['version'])

    def test_real_catalog_and_launch_route(self):
        catalog = machine.catalog()
        self.assertTrue({'word', 'excel', 'powerpoint', 'hbuilder', 'idea', 'weixin', 'calc'}.issubset(catalog))
        self.assertTrue(all(Path(item['path']).is_file() for item in catalog.values()))
        self.assertTrue(machine.icon(catalog['excel']['path']).startswith(b'\x89PNG'))
        with patch('machine.os.startfile') as start:
            machine.launch(catalog, 'excel')
            start.assert_called_once_with(catalog['excel']['path'])
            with self.assertRaises(ValueError):
                machine.launch(catalog, 'something-else')
            self.assertEqual(start.call_count, 1)
