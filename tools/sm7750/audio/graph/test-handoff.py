"""Audio verifier regression checks. No device or ARM64 tools required."""
import unittest
from handoff import verify


class Tests(unittest.TestCase):
    def setUp(self):
        self.buf = [0]*19200
        for i in range(9600):
            value = 6000 if i%48 >= 24 else -6000
            self.buf[2*i:2*i+2] = (value, -value//2)
        self.blocks = [[0], [2], list(range(0,19200,2)), [4], [6]]

    def test_clean(self):
        self.assertEqual(verify(self.buf,self.blocks), [[0],[2],[4],[6]])

    def test_missing_return(self):
        with self.assertRaises(ValueError): verify(self.buf,self.blocks[:-1])

    def test_missing_frame(self):
        del self.blocks[2][480]
        with self.assertRaises(ValueError): verify(self.buf,self.blocks)

    def test_channel_swap(self):
        self.buf[0],self.buf[1] = self.buf[1],self.buf[0]
        with self.assertRaises(ValueError): verify(self.buf,self.blocks)

    def test_discontinuity(self):
        self.blocks[2][480] += 2
        with self.assertRaises(ValueError): verify(self.buf,self.blocks)

    def test_trailing_corruption(self):
        self.buf[-1] = 0
        with self.assertRaises(ValueError): verify(self.buf,self.blocks)


if __name__ == '__main__':
    unittest.main()
