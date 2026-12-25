"""Linux host tests. No display, device mounts, SD or network."""
from pathlib import Path
import json
import runpy
import tempfile
import unittest
from types import SimpleNamespace
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
BRIDGE = runpy.run_path(str(HERE/'peel-3ds'))
SETTINGS = runpy.run_path(str(HERE.parents[1]/'system/rootfs/usr/libexec/banana/sa-settings-lizahar.py'))
COMPAT = b'retroidpocket,duolite\0qcom,sm6125\0'


class TestPeel(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)
        self.rom = self.root/'roms/3ds/한글 제목.3DSX'
        self.rom.parent.mkdir(parents=True)
        self.rom.touch()
        (self.root/'banana').mkdir()

    def test_route(self):
        plan = BRIDGE['plan']
        args = ['direct', str(self.rom)]
        self.assertEqual(plan(args, 'duolite\n', COMPAT, None), self.rom)
        self.assertIsNone(plan(['library'], 'duolite\n', COMPAT, None))
        for board, dt, lease in [('duo\n', COMPAT, None), ('duolite\n', COMPAT, '4'),
                                 ('duolite\n', b'qcom,sm7750\0', None)]:
            with self.assertRaises(ValueError):
                plan(args, board, dt, lease)
        with self.assertRaises(ValueError):
            plan(['direct', 'x.3ds'], 'duolite\n', COMPAT, None)

    def test_per_game(self):
        run = SETTINGS['run']
        values = {'peel_renderer':'vulkan', 'peel_filter_screen':'bottom',
                  'peel_shader_lookahead':'on', 'peel_resolution':'1.5'}
        args = SimpleNamespace(data=str(self.root/'banana'), game=str(self.rom), action='batch',
                               edits=json.dumps({'values':values}))
        with patch.dict(run.__globals__, lite_peel=lambda: True):
            result = run(args, False)
            self.assertTrue(result['ok'])
            path = SETTINGS['peel_profile'](self.root/'banana', self.rom)
            self.assertEqual(path.parent, self.root/'peel-duolite/games')
            saved = {o['key']:o['current'] for o in result['options']}
            for k, v in values.items():
                self.assertEqual(saved[k], v)
            args.game = str(self.rom.parent/'second.3ds')
            args.action = 'view'
            other = {o['key']:o['current'] for o in run(args, False)['options']}
            self.assertEqual(other['peel_renderer'], 'opengl')
            self.assertFalse((self.root/'peel').exists())
        self.assertEqual(SETTINGS['peel_profile'](self.root/'banana', self.rom).parent,
                         self.root/'peel/games')


if __name__ == '__main__':
    unittest.main()
