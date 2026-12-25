import unittest
import nes_tone


class TestNES(unittest.TestCase):
    def setUp(self):
        self.samples = []
        for hz in [440,880]:
            for n in range(9600):
                value = 1800 if (n*hz)%48000 < 24000 else -1800
                self.samples.extend([value,value])
        self.blocks = [[0],[0],[0,38398],[0],[0]]

    def test_program(self):
        rom = nes_tone.image()
        self.assertEqual(len(rom),16+16384+8192)
        self.assertEqual(rom[:6],b'NES\x1a\x01\x01')
        self.assertEqual(rom[16+16384-6:16+16384],b'\0\xc0'*3)

    def test_pair(self):
        self.assertEqual(len(nes_tone.verify(self.samples,self.blocks)),4)

    def test_reversed(self):
        with self.assertRaises(ValueError):
            nes_tone.verify(self.samples[::-1],self.blocks)

    def test_dropout(self):
        self.samples[9600:16000] = [0]*6400
        with self.assertRaises(ValueError):
            nes_tone.verify(self.samples,self.blocks)

    def test_alignment_and_right_channel(self):
        ref = [0]*10+self.samples
        buf = [0]*16+self.samples
        nes_tone.compare(buf,16,ref)
        buf[-1] += 5
        with self.assertRaises(ValueError):
            nes_tone.compare(buf,16,ref)

    def test_short(self):
        with self.assertRaises(ValueError):
            nes_tone.compare(self.samples[:-2],0,self.samples)

    def test_silence(self):
        with self.assertRaises(ValueError):
            nes_tone.compare(self.samples,0,[0]*200)


if __name__ == '__main__':
    unittest.main()
