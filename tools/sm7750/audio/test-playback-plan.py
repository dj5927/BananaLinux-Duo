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

    def test_playback_descriptors(self):
        from unittest.mock import patch
        from contextlib import ExitStack
        directory = self.root/'dev/snd'
        directory.mkdir(parents=True)
        nodes = {}
        for name, meta in self.data.items():
            path = directory/name
            path.touch()
            nodes[path.stat().st_ino] = meta
        real_stat, real_lstat = os.fstat, os.lstat

        def metadata(st):
            # Real file descriptors and inode changes, synthetic ALSA metadata.
            if not stat.S_ISREG(st.st_mode) or st.st_ino not in nodes:
                return st
            return SimpleNamespace(st_mode=stat.S_IFCHR, st_dev=st.st_dev,
                                   st_ino=st.st_ino, st_rdev=nodes[st.st_ino].st_rdev)

        with ExitStack() as scope:
            scope.enter_context(patch.object(os, 'fstat', lambda fd: metadata(real_stat(fd))))
            scope.enter_context(patch.object(os, 'lstat', lambda *a, **k: metadata(real_lstat(*a, **k))))
            for model in audio.PROFILES:
                self.identity(model)
                for route, name in [('speaker','pcmC2D0p'), ('headphones','pcmC2D1p')]:
                    with audio.playback_node(self.root, model, route) as (node, check):
                        self.assertFalse(os.get_inheritable(node))
                        with self.assertRaises(OSError):
                            os.read(node, 1)
                        with (directory/name).open('rb') as stream:
                            check(stream.fileno())
                        for other in ('controlC2','pcmC2D2c','pcmC0D0p','pcmC2D4p'):
                            with (directory/other).open('rb') as stream:
                                with self.assertRaises(ValueError):
                                    check(stream.fileno())
                    with self.assertRaises(OSError):
                        real_stat(node)
                    with audio.playback_config(self.root, model, route) as (pin_config, pin, verify):
                        index = 0 if route == 'speaker' else 1
                        self.assertEqual(pin_config, f'pcm.!default {{ type hw card 2 device {index} }}\n')
                        verify(pin)
                        with (directory/name).open('r+b') as writer:
                            verify(writer.fileno())
                        other = 'pcmC2D1p' if index == 0 else 'pcmC2D0p'
                        with (directory/other).open('r+b') as wrong:
                            with self.assertRaises(ValueError):
                                verify(wrong.fileno())
                    with self.assertRaises(OSError):
                        real_stat(pin)
            with audio.playback_node(self.root, model, 'speaker') as (node, check):
                path = directory/'pcmC2D0p'
                path.rename(directory/'old')
                path.touch()
                nodes[path.stat().st_ino] = self.data[path.name]
                with self.assertRaises(ValueError):
                    check(node)
                with path.open('rb') as replacement:
                    with self.assertRaises(ValueError):
                        check(replacement.fileno())
            with audio.playback_node(self.root, model, 'speaker') as (node, check):
                directory.rename(directory.parent/'removed')
                directory.mkdir()
                with self.assertRaises(ValueError):
                    check(node)

    def test_playback_refusals(self):
        directory = self.root/'dev/snd'
        directory.mkdir(parents=True)
        (directory/'pcmC2D0p').touch()
        (directory/'pcmC2D1p').symlink_to('pcmC2D0p')
        for route in ('speaker','headphones','control','capture','../pcmC2D0p'):
            with self.assertRaises(ValueError):
                with audio.playback_node(self.root,self.profile,route):
                    self.fail('non-PCM accepted')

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
