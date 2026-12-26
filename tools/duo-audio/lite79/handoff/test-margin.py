import unittest
from margin import measure

server = ''.join(f'arrival_us={i} frame=1 count=512 bits=16\nend_transfer_us={i+1000}\n'
                 for i in (10000,20000,30000,40000,50000))
home = 'released_us=24500\nHANDOFF 5 ms\nreleased_us=52000\nHANDOFF 3 ms\n'


class Margin(unittest.TestCase):
    def test_two_cues(self):
        self.assertEqual(measure(home, server, 16), [(5,3.5),(3,1.0)])

    def test_early_close(self):
        self.assertEqual(measure(home.replace('24500','20700'),server,16)[0],(5,-0.3))

    def test_bad_input(self):
        for h, s in ((home,server.replace('16','32')), (home,server+server),
                     (home+home,server), (home,server.replace('21000','18000')),
                     (home.replace('24500','31000'),server)):
            with self.assertRaises(ValueError):
                measure(h,s,16)


if __name__ == '__main__':
    unittest.main()
