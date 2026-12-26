"""Synthetic sysfs and device metadata. No device nodes required."""
import importlib.util
import os
from pathlib import Path
import stat
import tempfile
from types import SimpleNamespace
import unittest

spec = importlib.util.spec_from_file_location('audio', Path(__file__).with_name('playback-plan.py'))
audio = importlib.util.module_from_spec(spec)
spec.loader.exec_module(audio)


class Playback(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.dt = self.root/'sys/firmware/devicetree/base'
        (self.dt/'sound').mkdir(parents=True)
        self.sound = self.root/'sys/class/sound'
        self.sound.mkdir(parents=True)
        self.data = {}
        self.directory = SimpleNamespace(st_mode=stat.S_IFDIR, st_dev=1, st_ino=1)
        self.profile = 'retroid-duo'
        self.identity(self.profile)
        (self.dt/'sound/model').write_bytes(audio.MODEL)
        (self.dt/'sound/compatible').write_bytes(audio.COMPAT)
        self.card(0, False)
        self.card(2, True)

    def identity(self, profile):
        model, compat = audio.PROFILES[profile]
        (self.dt/'model').write_bytes(model)
        (self.dt/'compatible').write_bytes(compat)

    def card(self, index, internal):
        parent = self.root/f'sys/devices/test{index}/sound/card{index}'
        parent.mkdir(parents=True)
        (self.sound/parent.name).symlink_to(parent)
        (parent/'device').symlink_to(parent.parent.parent)
        if internal:
            (parent/'device/of_node').symlink_to(self.dt/'sound')
        for n, name in enumerate([f'controlC{index}', f'pcmC{index}D0p', f'pcmC{index}D1p',
                                  f'pcmC{index}D2c', f'pcmC{index}D3c', f'pcmC{index}D4p']):
            number = 7*index+n
            path = parent/name
            path.mkdir()
            (path/'dev').write_text(f'116:{number}\n')
            (self.sound/name).symlink_to(path)
            self.data[name] = SimpleNamespace(st_mode=stat.S_IFCHR, st_dev=1, st_ino=number+10, st_rdev=os.makedev(116, number))

    def inspect(self, path):
        if path == self.root/'dev/snd':
            return self.directory
        self.assertEqual(path.parent, self.root/'dev/snd')
        self.assertIn(path.name, ('controlC2', 'pcmC2D0p', 'pcmC2D1p'))
        return self.data[path.name]

    def check(self):
        return audio.plan(self.root, self.profile, self.inspect)

    def test_models(self):
        for profile in audio.PROFILES:
            self.profile = profile
            self.identity(profile)
            p = self.check()
            self.assertEqual([p[k]['name'] for k in ('control','speaker','headphones')],
                             ['controlC2','pcmC2D0p','pcmC2D1p'])
            self.assertEqual(len(p), 3)

    def test_plus_fallback(self):
        self.identity('retroid-duo-lite-plus')
        with self.assertRaises(ValueError): self.check()

    def test_ambiguous(self):
        self.card(3, True)
        with self.assertRaises(ValueError): self.check()

    def test_missing(self):
        (self.sound/'pcmC2D1p').unlink()
        with self.assertRaises(FileNotFoundError): self.check()

    def test_foreign_link(self):
        p = self.sound/'pcmC2D0p'
        p.unlink()
        p.symlink_to(self.sound/'pcmC0D0p')
        with self.assertRaises(ValueError): self.check()

    def test_numbers(self):
        for value in ['13:14\n','116:14\n','116:015\n','116:1048576\n','116:15\ntrailing']:
            (self.sound/'pcmC2D0p/dev').write_text(value)
            with self.assertRaises(ValueError): self.check()

    def test_metadata(self):
        item = self.data['pcmC2D0p']
        item.st_mode = stat.S_IFLNK
        with self.assertRaises(ValueError): self.check()
        item.st_mode = stat.S_IFCHR
        item.st_rdev = os.makedev(116, 41)
        with self.assertRaises(ValueError): self.check()

    def test_symlink_directory(self):
        self.directory.st_mode = stat.S_IFLNK
        with self.assertRaises(ValueError): self.check()

    def test_reused_device_number(self):
        for target in [self.directory, self.data['pcmC2D0p'], self.data['pcmC2D1p'],
                       self.data['controlC2']]:
            count = 0
            def inspect(path):
                nonlocal count
                if path.name == 'snd':
                    count += 1
                    if count == 2:
                        target.st_ino += 1000
                return self.inspect(path)
            with self.assertRaisesRegex(ValueError, 'nodes replaced'):
                audio.plan(self.root, self.profile, inspect)

    def test_removed_after_discovery(self):
        seen = set()
        def inspect(path):
            if path.name == 'pcmC2D1p' and path in seen:
                raise FileNotFoundError(path)
            seen.add(path)
            return self.inspect(path)
        with self.assertRaises(FileNotFoundError):
            audio.plan(self.root, self.profile, inspect)

    def test_rebind(self):
        def change(path):
            node = self.sound/'controlC2/dev'
            node.write_text('116:72\n')
            return self.inspect(path)
        with self.assertRaises(ValueError): audio.plan(self.root, self.profile, change)


    def test_diagnose_visibility(self):
        for profile in audio.PROFILES:
            self.identity(profile)
            self.assertEqual(audio.diagnose(self.root, profile, self.inspect), dict(stage='nodes-matched'))
            for missing in ('snd', 'controlC2', 'pcmC2D0p', 'pcmC2D1p'):
                def hidden(path):
                    if path.name == missing:
                        raise FileNotFoundError(str(path))
                    return self.inspect(path)
                report = audio.diagnose(self.root, profile, hidden)
                self.assertEqual(report['stage'], 'visibility')
                self.assertIn(missing, report['reason'])

    def test_diagnose_registration(self):
        (self.sound/'card2').unlink()
        report = audio.diagnose(self.root, self.profile, lambda path: self.fail('unexpected /dev access'))
        self.assertEqual(report['stage'], 'registration')

    def test_diagnose_hotplug(self):
        def unplug(path):
            (self.sound/'card2').unlink(missing_ok=True)
            raise FileNotFoundError(str(path))
        self.assertEqual(audio.diagnose(self.root, self.profile, unplug)['stage'], 'registration')

    def test_diagnose_invalid_node(self):
        self.data['pcmC2D0p'].st_mode = stat.S_IFREG
        self.assertEqual(audio.diagnose(self.root, self.profile, self.inspect)['stage'], 'visibility')


if __name__ == '__main__':
    unittest.main()
