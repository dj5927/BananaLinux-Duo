"""Fault injection. No ALSA device or library is opened."""
import errno
import unittest
from unittest.mock import patch
import manager


class Fake:
    def __init__(self, fail):
        self.fail = fail
        self.log = []
        self.enabled = None

    def snd_use_case_mgr_open(self, handle, card):
        self.log.append('open')
        if 'open' in self.fail:
            return -errno.ENODEV
        handle._obj.value=1
        return 0

    def snd_use_case_mgr_close(self, handle):
        self.log.append('close')
        return -errno.EIO if 'close' in self.fail else 0

    def snd_use_case_set(self, handle, op, value):
        event = value.decode() if op==b'_verb' else op.decode()
        self.log.append(event)
        if event=='_enadev':
            self.enabled = value
        else:
            self.enabled = None
        return -errno.EIO if event in self.fail else 0

    def snd_use_case_get_list(self, handle, name, items):
        if self.enabled:
            if 'get' in self.fail:
                return -errno.EIO
            if 'mismatch' in self.fail:
                return 0
            raise AssertionError('unexpected read')
        return 0


class Tests(unittest.TestCase):
    def run_failure(self, fail, expected, error=OSError):
        lib=Fake(fail)
        with patch.object(manager,'api',return_value=lib):
            with self.assertRaises(error):
                with manager.playback() as m:
                    m('_verb','HiFi')
                    m('_enadev','Speaker')
        self.assertEqual(lib.log,expected)

    def test_open(self):
        self.run_failure({'open'},['open'])

    def test_verb(self):
        self.run_failure({'HiFi'},['open','HiFi','Inactive','close'])

    def test_partial_enable(self):
        expected=['open','HiFi','_enadev','_disdev','Inactive','close']
        for failure in ('_enadev','get','mismatch','_disdev','Inactive','close'):
            with self.subTest(failure=failure):
                self.run_failure({failure,'mismatch'} if failure in ('_disdev','Inactive','close') else {failure},
                                 expected,ValueError if failure=='mismatch' else OSError)

    def test_multiple_errors(self):
        self.run_failure({'_enadev','_disdev','Inactive','close'},
                         ['open','HiFi','_enadev','_disdev','Inactive','close'])


if __name__=='__main__':
    unittest.main(verbosity=2)
