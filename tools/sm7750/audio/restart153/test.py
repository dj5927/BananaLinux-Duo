"""Virtual UCM and synthetic controls only."""
from contextlib import contextmanager, ExitStack
from pathlib import Path
import os
import runpy
import sys
import unittest
import restart

base=Path(__file__).resolve().parent.parent
sys.path.insert(0,str(base/'ucm132'))
ctx=runpy.run_path(str(base/'ucm132/test.py'))
broker,plan,route,manager,simulate,library,fixture=(
    ctx[key] for key in ('broker','plan','route','manager','simulate','library','fixture'))

class Playback(ctx['Tests']):
    def execute(self, initial, count, failure=None):
        seen=[]
        closed=[]
        self.events.clear()
        @contextmanager
        def acquire(g):
            self.assertEqual(closed,list(range(g)))
            jack=initial^(g%2)
            simulate(jack,0,2 if failure=='read' else 0)
            with ExitStack() as stack:
                fd=os.open(self.directory/'controlC2',os.O_RDONLY|os.O_NONBLOCK)
                stack.callback(os.close,fd)
                r,w=os.pipe2(os.O_NONBLOCK)
                stack.callback(os.close,r)
                stack.callback(os.close,w)
                os.write(w,bytes([g,255]))
                mixer=stack.enter_context(manager.playback())
                self.sink=fixture['Sink']()
                def dispatch(level):
                    self.assertEqual(mixer.enabled(),(manager.DEVICES[jack],))
                    self.assertEqual(os.read(r,1),bytes([g]))
                    self.assertEqual(level.command('get'),0)
                    self.assertTrue(self.sink.muted)
                    seen.append(g)
                    level.command('set',25)
                    if g==count:return False
                    simulate(1-jack,65 if failure=='overflow' else 1,0)
                    return True
                try:
                    yield fd,r,mixer,self.start,dispatch
                finally:
                    self.assertTrue(self.sink.muted)
                    if seen:
                        self.assertEqual(self.events[-1],('stop',None))
                        self.assertEqual(os.read(r,1),b'\xff')
            closed.append(g)
            if failure=='close':raise OSError('cleanup failed')
        result=restart.run(broker,plan,route,library,self.root,self.profile,acquire,clock=lambda:0)
        self.assertEqual(result,count)
        self.assertEqual(seen,list(range(count+1)))
        self.assertEqual(closed,seen)

    def test_reconnect(self):
        for model in plan.PROFILES:
            self.profile=model
            self.identity(model)
            for initial in (0,1):
                with self.subTest(model=model,initial=initial):
                    self.execute(initial,2)
                    with self.assertRaisesRegex(RuntimeError,'repeated jack'):
                        self.execute(initial,4)
                    with self.assertRaisesRegex(OSError,'cleanup failed'):
                        self.execute(initial,1,'close')
                    for fault in ('read','overflow'):
                        with self.assertRaises(ValueError):
                            self.execute(initial,1,fault)

if __name__=='__main__':
    p=Path(os.environ['ALSA_CONFIG_UCM2'])/'RetroidPocket/ELIZA/HiFi.conf'
    if 'cset' in p.read_text() or 'TestEliza' not in p.read_text():
        raise ValueError('virtual playback only')
    unittest.main(verbosity=2)
