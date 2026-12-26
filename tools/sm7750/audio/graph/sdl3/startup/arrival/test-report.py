import unittest
from report import measure

HOME = 'first-cue accepted_ms=30 clock_ms=40\nfirst-cue accepted_ms=20 clock_ms=900'
SERVER = '\n'.join(f'arrival_us={t} frame=2 count=512 bits=16' for t in (65000,200000,700000,940000,1300000))


class Arrival(unittest.TestCase):
    def test_clock(self):
        for bits in (16,32):
            rows=measure(HOME,SERVER.replace('bits=16','bits='+str(bits)),bits)
            self.assertEqual(rows['cold']['request_to_sink_ms'],55)
            self.assertEqual(rows['return']['request_to_sink_ms'],60)
            self.assertEqual(rows['return']['to_sink_ms'],40)

    def test_explicit_request(self):
        warm=HOME+'\nrequested_us=10050\nrequested_us=880500'
        self.assertEqual(measure(warm,SERVER,16)['cold']['request_to_sink_ms'],54.95)
        with self.assertRaises(ValueError):
            measure(warm.replace('10050','40000'),SERVER,16)

    def test_wrong_burst(self):
        for bad in (SERVER.split('\n',1)[1],SERVER+'\n'+SERVER,SERVER.replace('bits=16','bits=32'),
                    SERVER.replace('frame=2','frame=512'),SERVER.replace('65000','15000'),
                    SERVER.replace('700000','920000'),SERVER.replace('700000','100000')):
            with self.assertRaises(ValueError):
                measure(HOME,bad,16)

    def test_missing_request(self):
        with self.assertRaises(ValueError):
            measure('',SERVER,16)


if __name__=='__main__':
    unittest.main()
