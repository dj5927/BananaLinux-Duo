"""Simulated stereo recordings; no device access."""
import unittest
from marker_check import check, EXPECTED, FRAMES


def recording():
    data = []
    for i, bit in enumerate(EXPECTED):
        data.extend([3000 if (i//24)%2 else -3000, 3000 if bit else -3000])
    return data


class Markers(unittest.TestCase):
    def test_complete(self):
        self.assertEqual(check([0]*64+recording()+[0]*64, 3000), FRAMES)

    def test_cuts(self):
        data = recording()
        for start, end in [(152, 0), (0, 152), (27, 125)]:
            with self.assertRaisesRegex(ValueError, f'leading_loss_frames={start} trailing_loss_frames={end}'):
                check(data[2*start:2*(FRAMES-end)], 3000)

    def test_interior(self):
        data = recording()
        for bad in (data[:6000]+data[6304:], data[:6000]+[0]*304+data[6304:],
                    data+data, data[:-1], [], data[:24]):
            with self.assertRaises(ValueError):
                check(bad, 3000)
        for channel in (0, 1):
            bad = data.copy()
            bad[6000+channel] *= -1
            with self.assertRaises(ValueError):
                check(bad, 3000)


if __name__ == '__main__':
    unittest.main()
