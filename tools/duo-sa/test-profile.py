import configparser
from pathlib import Path
import tempfile
import unittest
from lite_profile import choices, flycast_config, psp_config


class Profile(unittest.TestCase):
    def setUp(self):
        area = tempfile.TemporaryDirectory()
        self.addCleanup(area.cleanup)
        self.base = Path(area.name).resolve()
        self.title = 'psp/테스트 게임.iso'
        self.settings = self.base/'rpg-per-game.conf'

    def write(self, **fields):
        self.settings.write_text(''.join(self.title.encode().hex()+'.'+k+' = '+v+'\n'
                                         for k, v in fields.items()))

    def test_ps2_settings(self):
        self.title = 'ps2/한글 게임.chd'
        self.write(ps2_resolution='1.5', ee_cycle_rate='-2', ee_cycle_skip='1', turbo_speed='2')
        self.assertEqual(choices(self.base, self.title, 'ps2'), {
            'ps2_resolution': '1.5', 'ee_cycle_rate': '-2',
            'ee_cycle_skip': '1', 'turbo_speed': '2'})
        self.assertFalse(choices(self.base, 'ps2/다른 게임.chd', 'ps2'))
        self.assertFalse(choices(self.base, self.title, 'psp'))

    def test_ps2_invalid_and_reset(self):
        self.title = 'ps2/Fixture.iso'
        (self.base/'emulator-defaults.conf').write_text('ps2.ps2_resolution = 2\n')
        self.write(ps2_resolution='auto', ee_cycle_rate='2', ee_cycle_skip='-1',
                   turbo_speed='10', resolution='3')
        self.assertFalse(choices(self.base, self.title, 'ps2'))

    def test_isolation(self):
        self.write(resolution='3', frameskip='0', sound='off')
        values = choices(self.base, self.title, 'psp')
        self.assertEqual(values, {'resolution':'3', 'frameskip':'0', 'sound':'off'})
        self.assertFalse(choices(self.base, self.title+'.old', 'psp'))
        self.assertFalse(choices(self.base, None, 'psp'))

    def test_transient_psp(self):
        source = self.base/'memstick/PSP/SYSTEM/ppsspp.ini'
        source.parent.mkdir(parents=True)
        original = '[Graphics]\nInternalResolution = 2\nAutoFrameSkip = True\n[SystemParam]\nLanguage = 9\n'
        source.write_text(original)
        args = psp_config(self.base, self.base, dict(resolution='1', frameskip='2', sound='off'))
        self.assertEqual(source.read_text(), original)
        cfg = configparser.ConfigParser()
        cfg.read(args[0].removeprefix('--config='))
        self.assertEqual(cfg['Graphics']['InternalResolution'], '1')
        self.assertEqual(cfg['Graphics']['FrameSkip'], '2')
        self.assertFalse(cfg['Graphics'].getboolean('AutoFrameSkip'))
        self.assertFalse(cfg['Sound'].getboolean('Enable'))
        self.assertEqual(cfg['SystemParam']['Language'], '9')
        self.assertEqual(psp_config(self.base, self.base, {}), [])

    def test_flycast(self):
        self.write(resolution='2', frameskip='0', fps='on', vsync='off')
        flags = flycast_config(choices(self.base, self.title, 'dreamcast'))
        self.assertEqual(flags, 'config:rend.Resolution=960,config:ta.skip=0,config:rend.vsync=no,config:rend.ShowFPS=yes')

    def test_validation(self):
        self.write(resolution='0,config:foo=x', sound='9', vsync='auto')
        (self.base/'emulator-defaults.conf').write_text('psp.vsync=on\npsp.frameskip=0\n')
        self.assertEqual(choices(self.base, self.title, 'psp'), {'frameskip':'0'})
        self.assertFalse(flycast_config({'sound':'off'}))

    def test_link(self):
        self.settings.symlink_to(self.base/'other')
        with self.assertRaises(OSError):
            choices(self.base, self.title, 'psp')


if __name__ == '__main__':
    unittest.main()
