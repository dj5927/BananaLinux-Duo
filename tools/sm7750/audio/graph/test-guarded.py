"""Exercise the supervisor with owned Linux child processes and ordinary files."""
from contextlib import ExitStack
import os
from pathlib import Path
import stat
import subprocess
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch
from guarded import open_level, writer_check


class Writer(unittest.TestCase):
    def setUp(self):
        self.stack = ExitStack()
        self.addCleanup(self.stack.close)
        root = Path(self.stack.enter_context(tempfile.TemporaryDirectory()))
        self.pcm = root/'speaker'
        self.other = root/'headphones'
        self.pcm.touch()
        self.other.touch()
        self.pin = os.open(self.pcm, os.O_PATH)
        self.stack.callback(os.close, self.pin)

    def validate(self, ref):
        if not os.path.samestat(os.fstat(ref), self.pcm.lstat()):
            raise ValueError('changed route')

    def child(self, *opens):
        fds = [os.open(path, flags) for path,flags in opens]
        try:
            child = subprocess.Popen(['/bin/cat'], stdin=subprocess.PIPE,
                                     stdout=subprocess.DEVNULL, pass_fds=fds)
        finally:
            for fd in fds:
                os.close(fd)
        self.stack.callback(child.communicate)
        return child, writer_check(child,self.pin,self.validate)

    def test_output(self):
        for mode in (os.O_RDWR, os.O_WRONLY):
            child, check = self.child((self.pcm,mode))
            check()
            child.terminate()
            child.wait(timeout=2)
            with self.assertRaises(RuntimeError):
                check()

    def test_wrong_writer(self):
        for opens in ([], [(self.pcm,os.O_PATH)], [(self.pcm,os.O_RDONLY)],
                      [(self.other, os.O_WRONLY)], [(self.pcm,os.O_RDWR)]*2):
            child, check = self.child(*opens)
            with self.assertRaises(ValueError):
                check()

    def test_extra_sound_device(self):
        child, check = self.child((self.pcm,os.O_RDWR),(self.other,os.O_RDONLY))
        real = os.fstat
        other = self.other.stat()
        def device(fd):
            info = real(fd)
            if os.path.samestat(other,info):
                return SimpleNamespace(st_mode=stat.S_IFCHR,st_ino=info.st_ino,
                                       st_dev=info.st_dev,st_rdev=os.makedev(116,12))
            return info
        with patch.object(os,'fstat',device):
            with self.assertRaisesRegex(ValueError,'unexpected ALSA'):
                check()

    def test_loss_during_unmute(self):
        child, _ = self.child((self.pcm,os.O_RDWR))
        events=[]
        def invoke(op,*args):
            events.append((op,args))
            if op=='get-volume':
                return b'Volume: 0.00 [MUTED]' if len(events)==1 or len(events)==2 else b'Volume: 0.50 [MUTED]'
            if op=='set-mute' and args==('0',):
                self.other.replace(self.pcm)
        volume=open_level(child,self.pin,self.validate,invoke,child.terminate)
        with self.assertRaisesRegex(ValueError,'changed route'):
            volume.command('set',50)
        self.assertEqual(events[-2:],[('set-mute',('0',)),('set-mute',('1',))])
        child.wait(timeout=2)
        self.assertTrue(volume.retired)

    def test_replaced(self):
        child, check = self.child((self.pcm,os.O_RDWR))
        check()
        self.other.replace(self.pcm)
        with self.assertRaisesRegex(ValueError,'changed route'):
            check()


if __name__=='__main__':
    unittest.main()
