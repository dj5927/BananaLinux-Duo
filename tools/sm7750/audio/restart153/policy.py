"""Exercise retry timing and error propagation without touching audio devices."""
from contextlib import contextmanager
from types import SimpleNamespace
import unittest
import restart

class Transition(ValueError):
    pass

class Policy(unittest.TestCase):
    def execute(self, times, failure=False):
        calls=[]
        @contextmanager
        def acquire(g):
            self.assertEqual(calls,list(range(g)))
            try:
                yield (None,)*5
            finally:
                calls.append(g)
        def serve(*args):
            if failure:
                try:
                    raise OSError('original failure')
                finally:
                    raise Transition('cleanup sample')
            if len(calls)<len(times):
                raise Transition('change')
        api=SimpleNamespace(serve=serve,JackTransition=Transition)
        return restart.run(api,None,None,None,None,None,acquire,clock=iter(times).__next__)

    def test_bound(self):
        with self.assertRaisesRegex(RuntimeError,'repeated jack'):
            self.execute([0,0.5,1.0,1.999])
        self.assertEqual(self.execute([0,0.5,1.0,2.0]),4)
        self.assertEqual(self.execute([0,3,6,9,12]),5)

    def test_failure_chain(self):
        with self.assertRaises(Transition) as exc:
            self.execute([],True)
        self.assertIsInstance(exc.exception.__context__,OSError)

if __name__=='__main__':
    unittest.main(verbosity=2)
