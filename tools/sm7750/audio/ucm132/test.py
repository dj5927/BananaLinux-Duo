"""Run on the virtual UCM tree only. No physical card or sound device."""
import ctypes
import os
from pathlib import Path
import runpy
import sys
import unittest

import manager

base = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(base/'broker126'), str(base/'graph/eliza109')]
import broker
import route
fixture = runpy.run_path(str(base/'graph/eliza109/test-route.py'))
plan = fixture['plan']
library = Path(os.environ['FAKE_LIBRARY'])
simulate = ctypes.CDLL(str(library)).simulate
simulate.argtypes = [ctypes.c_int]*3
simulate.restype = None


class Tests(unittest.TestCase):
    card = fixture['Routes'].card
    identity = fixture['Routes'].identity
    setUp = fixture['Routes'].setUp
    start = fixture['Routes'].start

    def session(self, jack, failure=None):
        self.events.clear()
        self.sink = fixture['Sink']()
        simulate(jack, 0, 0)
        r, w = os.pipe2(os.O_NONBLOCK)
        self.addCleanup(os.close,r)
        self.addCleanup(os.close,w)
        os.write(w,b'12')
        name = manager.DEVICES[jack]
        with manager.playback() as mixer:
            def start(config,fd,check):
                self.assertEqual(mixer.enabled(),(name,))
                if failure == 'start':
                    raise OSError('test start')
                return self.start(config,fd,check)

            def dispatch(level):
                self.assertEqual(os.read(r,1),b'1')
                self.assertEqual(mixer.enabled(),(name,))
                self.assertEqual(level.command('get'),0)
                level.command('set',25)
                self.assertFalse(self.sink.muted)
                if failure == 'change':
                    simulate(1-jack,1-jack,0)
                    return True
                return False

            try:
                broker.serve(plan,route,library,self.root,self.profile,self.fd,
                             r,mixer,start,dispatch)
            finally:
                self.assertFalse(mixer.active)
                self.assertIsNone(mixer.device)
                self.assertTrue(self.sink.muted)
                if failure != 'start':
                    self.assertEqual(self.events[-1],('stop',None))
        with self.assertRaises(RuntimeError):
            mixer.enabled()

    def test_boards(self):
        for profile in plan.PROFILES:
            self.profile=profile
            self.identity(profile)
            for jack in (0,1):
                with self.subTest(board=profile,jack=jack):
                    self.session(jack)
                    with self.assertRaisesRegex(OSError,'test start'):
                        self.session(jack,'start')
                    with self.assertRaisesRegex(ValueError,'changed'):
                        self.session(jack,'change')
                    self.session(1-jack)

    def test_exclusive(self):
        with manager.playback() as mixer:
            mixer('_verb','HiFi')
            for bad in ('Mic','Headset','Invalid'):
                with self.assertRaises(ValueError):
                    mixer('_enadev',bad)
            mixer('_enadev','Speaker')
            with self.assertRaises(ValueError):
                mixer('_enadev','Headphones')
            self.assertEqual(mixer.enabled(),('Speaker',))
        self.assertFalse(mixer.active)
        self.assertIsNone(mixer.device)


if __name__ == '__main__':
    path=Path(os.environ['ALSA_CONFIG_UCM2'])/'RetroidPocket/ELIZA/HiFi.conf'
    if 'cset' in path.read_text() or 'TestEliza' not in path.read_text():
        raise ValueError('require virtual playback-only tree')
    unittest.main(verbosity=2)
