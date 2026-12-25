import unittest
from report import summarize

A = ('duo-frame n=120 span_ms=2000.00 presented_fps=60.00 read_ms=3.000 '
     'rotate_hud_ms=1.000 flip_ms=5.000')
B = ('duo-frame n=15 span_ms=3000.00 presented_fps=5.00 read_ms=12.000 '
     'rotate_hud_ms=1.000 flip_ms=5.000')


class Report(unittest.TestCase):
    def test_weighted(self):
        result = summarize(['sensitive.log ' + A, B])
        self.assertEqual(result['presented_fps'], 27)
        self.assertEqual(result['mean_per_frame']['read_ms'], 4)
        self.assertNotIn('sensitive', str(result))

    def test_bad(self):
        for line in [A[:-3], A.replace('3.000', '300.000'),
                     B.replace('5.00 ', '60.00 '), 'unrelated']:
            with self.assertRaises(ValueError):
                summarize([line])


if __name__ == '__main__':
    unittest.main()
