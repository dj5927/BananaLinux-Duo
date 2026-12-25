"""No sound devices or subprocesses. Exercise failed and stale responses."""
import unittest
from level import Level, muted_config, read_level


class Sink:
    def __init__(self):
        self.gain = '0.00'
        self.muted = True
        self.events = []
        self.ignore = False

    def invoke(self, op, arg=None):
        if op == 'get-volume':
            return ('Volume: ' + self.gain + (' [MUTED]' if self.muted else '')).encode()
        self.events.append((op,arg))
        if op == 'set-mute':
            self.muted = arg == '1'
        elif op == 'set-volume' and not self.ignore:
            self.gain = arg


class Levels(unittest.TestCase):
    def test_order(self):
        s = Sink()
        level = Level(s.invoke)
        self.assertEqual(level.command('up',5), 5)
        self.assertEqual(level.command('up',100), 100)
        self.assertEqual(level.command('get'), 100)
        self.assertEqual(level.command('set',43), 43)
        self.assertEqual(level.command('down',99), 0)
        self.assertEqual(s.events, [('set-volume','0.05'),('set-mute','0'),
                                    ('set-volume','1.00'),('set-volume','0.43'),
                                    ('set-mute','1'),('set-volume','0.00')])

    def test_rejected(self):
        s = Sink()
        level = Level(s.invoke)
        for action,value in [('up',-1),('down',101),('set',True),('set','50'),
                             ('set',None),('get',40),('toggle',1)]:
            with self.assertRaises(ValueError):
                level.command(action,value)
        self.assertFalse(s.events)
        for text in (b'Volume: 1.01',b'Volume: NAN',b'Volume: 0.00 [MUTED] extra'):
            with self.assertRaises(ValueError):
                read_level(text)

    def test_fault(self):
        s = Sink()
        s.ignore = True
        level = Level(s.invoke)
        with self.assertRaises(ValueError):
            level.command('up',30)
        self.assertNotIn(('set-mute','0'),s.events)
        self.assertTrue(s.muted)
        with self.assertRaises(RuntimeError):
            level.command('get')

    def test_restart(self):
        s = Sink()
        s.gain, s.muted = '1.00', False
        with self.assertRaises(ValueError):
            Level(s.invoke)
        self.assertTrue(s.muted)

    def test_template(self):
        for text in ('','node.name = banana-local\n'*2,muted_config('node.name = banana-local')):
            with self.assertRaises(ValueError):
                muted_config(text)


class Waveform(unittest.TestCase):
    def test_stereo(self):
        from gain import verify_gain
        samples = [0, 0]
        for tone, scale in [(3000, 0.125), (6000, 0.421875)]:
            for frame in range(4800):
                offset = {0: 900, 4799: 500}.get(frame, 0)
                left = (tone + offset) * scale * (-1 if frame % 48 >= 24 else 1)
                samples.extend([round(left), round(-left / 2)])
            samples.extend([0, 0])
        verify_gain(samples)
        for damaged in ([50, 0] + samples, samples[4:], samples[:-4],
                        samples[:5] + [0] + samples[6:],
                        samples[:100] + [0, 0] + samples[100:]):
            with self.assertRaises(ValueError):
                verify_gain(damaged)


if __name__ == '__main__':
    unittest.main()
