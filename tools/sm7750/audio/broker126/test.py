import ctypes
import os
from pathlib import Path
import runpy
import sys
import unittest
from unittest.mock import patch
import broker

base = Path(__file__).resolve().parent.parent/'graph/eliza109'
sys.path.insert(0,str(base))
import route
fixture = runpy.run_path(str(base/'test-route.py'))
plan = fixture['plan']
library = Path(os.environ['FAKE_LIBRARY'])
simulate = ctypes.CDLL(str(library)).simulate
simulate.argtypes = [ctypes.c_int]*3
simulate.restype = None


class Tests(unittest.TestCase):
    card = fixture['Routes'].card
    identity = fixture['Routes'].identity
    setUp = fixture['Routes'].setUp
    mixer = fixture['Routes'].mixer
    start = fixture['Routes'].start

    def run_session(self, callback, payload=b'12', hangup=False):
        r,w = os.pipe2(os.O_NONBLOCK)
        try:
            os.write(w,payload)
            if hangup:
                os.close(w)
                w = -1
            def dispatch(level):
                return callback(os.read(r,1),level)
            broker.serve(plan,route,library,self.root,self.profile,self.fd,
                         r,self.mixer,self.start,dispatch)
        finally:
            os.close(r)
            if w >= 0:
                os.close(w)

    def test_routes(self):
        for profile in plan.PROFILES:
            self.profile = profile
            self.identity(profile)
            for value, target in enumerate(('Speaker','Headphones')):
                self.events.clear()
                self.sink = fixture["Sink"]()
                simulate(value,0,0)
                def dispatch(key,level):
                    self.assertEqual(level.command('get'),0)
                    level.command('set',25)
                    self.assertFalse(self.sink.muted)
                    return False
                self.run_session(dispatch)
                self.assertTrue(self.sink.muted)
                self.assertIn(('_enadev',target),self.events)
                self.assertEqual(self.events[-3:],[('stop',None),('_disdev',target),('_verb','Inactive')])

    def test_invalid_start(self):
        for state in ((0,0,1),(0,0,2),(3,0,0),(0,65,0)):
            simulate(*state)
            with self.assertRaises((ValueError,OSError)):
                self.run_session(lambda *_:self.fail('unexpected dispatch'))
            self.assertFalse(self.events)

    def test_race(self):
        for state in ((1,1,0),(0,1,0),(0,65,0),(0,0,2),(1,0,0)):
            self.events.clear()
            self.sink = fixture["Sink"]()
            simulate(0,0,0)
            calls = []
            def dispatch(key,level):
                calls.append(key)
                level.command('set',25)
                simulate(*state)
                return True
            with self.assertRaises((ValueError,OSError)):
                self.run_session(dispatch)
            self.assertEqual(calls,[b'1'])
            self.assertTrue(self.sink.muted)
            self.assertEqual(self.events[-3:],[('stop',None),('_disdev','Speaker'),('_verb','Inactive')])

    def test_idle_change(self):
        # Leave the menu pipe empty after the first command. The timeout
        # must detect the new state without a queued notification.
        simulate(0,0,0)
        calls = []
        def dispatch(key, level):
            calls.append(key)
            level.command('set',25)
            simulate(1,0,0)
            return True
        with self.assertRaises(ValueError):
            self.run_session(dispatch, payload=b'1')
        self.assertEqual(calls,[b'1'])
        self.assertTrue(self.sink.muted)
        self.assertIn(('stop',None),self.events)

    def test_command_hangup(self):
        simulate(0,0,0)
        with self.assertRaises(OSError):
            self.run_session(lambda *_:self.fail('stale command'),hangup=True)
        self.assertTrue(self.sink.muted)
        self.assertIn(('stop',None),self.events)

    def test_bounce(self):
        simulate(0,0,0)
        with patch.object(broker.time,'sleep',lambda _:simulate(1,1,0)):
            with self.assertRaises(ValueError):
                self.run_session(lambda *_:self.fail('unexpected dispatch'))
        self.assertFalse(self.events)


unittest.main(verbosity=2)
