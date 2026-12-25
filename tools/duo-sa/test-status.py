import os
from pathlib import Path
import signal
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

from lite_gnw import main, menu_available
import lite_status


class Status(unittest.TestCase):
    def test_pid_and_contents(self):
        with tempfile.TemporaryDirectory() as folder:
            target = Path(folder) / ('mkxp-status-' + str(os.getpid()))
            def redirect(p):
                return Path(folder) if p == '/run/banana' else Path(p)
            with patch.object(lite_status, 'Path', redirect), patch.dict(os.environ, {
                    'BANANA_EASY_STATUS_FILE': str(target) + '0'}):
                self.assertFalse(lite_status.report('MAME'))
                self.assertFalse(target.exists())
                os.environ['BANANA_EASY_STATUS_FILE'] = str(target)
                self.assertTrue(lite_status.report('MAME', 'quit,menu'))
                expected = 'running\nMAME\nBANANA_SA_CAPS_V1:quit,menu\n'
                self.assertEqual(target.read_text(), expected)
                for detail, caps in [('A\nB','quit'), ('x'*64,'quit'), ('MAME','save')]:
                    with self.assertRaises(ValueError):
                        lite_status.report(detail, caps)
                self.assertEqual(target.read_text(), expected)
                self.assertEqual(list(target.parent.iterdir()), [target])

    def test_menu_signal_only_after_handler(self):
        self.assertFalse(menu_available('SigCgt:\t00000000'))
        self.assertFalse(menu_available('SigIgn:\tffffffff'))
        code = """import signal
signal.signal(signal.SIGUSR1, lambda *_: print('menu',flush=True))
print('ready',flush=True)
input()
"""
        with subprocess.Popen([sys.executable, '-c', code], stdin=subprocess.PIPE,
                              stdout=subprocess.PIPE, text=True) as proc:
            self.assertEqual(proc.stdout.readline().strip(), 'ready')
            status = Path('/proc', str(proc.pid), 'status').read_text()
            self.assertTrue(menu_available(status))
            proc.send_signal(signal.SIGUSR1)
            import select
            self.assertTrue(select.select([proc.stdout], [], [], 3)[0])
            self.assertEqual(proc.stdout.readline().strip(), 'menu')
            proc.communicate('\n', timeout=3)

    def test_bad_driver(self):
        self.assertEqual(main(['../bad']), 2)
        self.assertEqual(main([]), 2)


if __name__ == '__main__':
    unittest.main()
