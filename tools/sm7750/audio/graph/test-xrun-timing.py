import json
import unittest
from xrun_timing import inspect, summarize

events = [[1,'launch'], [5,'game exited'], [8,'return']]


def log(rows, graph=0, target=0):
    return (f'Observed phases (us) {json.dumps(rows)}\n'
            f'PipeWire target xrun messages: {target}\n'
            f'PipeWire graph xrun messages: {graph}\n')


class Timing(unittest.TestCase):
    def test_intervals(self):
        rows = sorted(events + [[n,'graph xrun'] for n in (0,4,6,10)])
        self.assertEqual([(r['phase'],r['elapsed_us']) for r in summarize(rows)],
                         [('startup',0), ('game',3), ('exit',1), ('home',2)])

    def test_multiple(self):
        self.assertEqual(inspect(log(events)+log(events+[[14,'target xrun']],target=1)),
                         [[], [dict(kind='target xrun',phase='home',elapsed_us=6)]])

    def test_incomplete(self):
        for text in ('', log(events[:-1]), log(events,graph=1), log(events,target=1),
                     log(events+[[7,'cue accepted']]), log(events*2),
                     log(events+[[8,'graph xrun']]),log(events).split('PipeWire')[0]):
            with self.assertRaises(ValueError):
                inspect(text)


if __name__ == '__main__':
    unittest.main()
