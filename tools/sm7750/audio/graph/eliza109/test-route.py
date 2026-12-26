"""Synthetic ELIZA topology, temporary files, no real mixer operations."""
import importlib.util
import os
from pathlib import Path
import stat
import sys
from types import SimpleNamespace
import unittest
from unittest.mock import patch
from route import session, jack_function

graph = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(graph))
from guarded import GuardedLevel


def module(path):
    spec=importlib.util.spec_from_file_location(path.stem,path)
    mod=importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


fixture=module(graph.parent/'test-playback-plan.py')
plan=fixture.audio
Sink=module(graph/'test-level.py').Sink


class Routes(unittest.TestCase):
    def setUp(self):
        fixture.Playback.setUp(self)
        self.directory=self.root/'dev/snd'
        self.directory.mkdir(parents=True)
        devices={}
        for name,entry in self.data.items():
            p=self.directory/name
            p.touch()
            devices[p.stat().st_ino]=entry.st_rdev
        def wrap(fn):
            def run(*args, **kwargs):
                st=fn(*args, **kwargs)
                if st.st_ino in devices and stat.S_ISREG(st.st_mode):
                    return SimpleNamespace(st_mode=stat.S_IFCHR,st_ino=st.st_ino,
                                           st_dev=st.st_dev,st_rdev=devices[st.st_ino])
                return st
            return run
        for key in ('fstat','lstat'):
            mock=patch.object(os,key,wrap(getattr(os,key)))
            mock.start()
            self.addCleanup(mock.stop)
        self.fd=os.open(self.directory/'controlC2',os.O_RDONLY)
        self.addCleanup(os.close,self.fd)
        self.state=0
        self.events=[]
        self.failure=None
        self.sink=Sink()

    card=fixture.Playback.card
    identity=fixture.Playback.identity

    def mixer(self,op,name):
        self.events.append((op,name))
        if op==self.failure:
            raise OSError(op)

    def start(self,config,fd,validate):
        self.events.append(('open',config))
        return GuardedLevel(self.sink.invoke,lambda:validate(fd),
                            lambda:self.events.append(('stop',None)))

    def route(self,target='speaker'):
        return session(plan,self.root,self.profile,self.fd,lambda fd:self.state,
                       self.mixer,self.start,target)

    def test_both_boards(self):
        for profile in plan.PROFILES:
            self.profile=profile
            self.identity(profile)
            for index,target in enumerate(('speaker','headphones')):
                self.events.clear()
                self.state=index
                with self.route(target) as volume:
                    self.assertTrue(self.sink.muted)
                    volume.command('set',25)
                    self.assertFalse(self.sink.muted)
                self.assertTrue(self.sink.muted)
                self.assertEqual(self.events,[
                    ('_verb','HiFi'),('_enadev',target.title()),
                    ('open',f'pcm.!default {{ type hw card 2 device {index} }}\n'),
                    ('stop',None),('_disdev',target.title()),('_verb','Inactive')])

    def test_invalid_at_open(self):
        for state in (None,-1,2,True,1):
            self.state=state
            with self.assertRaises(ValueError):
                with self.route():
                    self.fail('unexpected open')
        self.assertEqual(self.events,[])

    def test_unplug(self):
        for state in (0,-1):
            self.state=1
            self.sink=Sink()
            with self.assertRaises(ValueError):
                with self.route('headphones') as level:
                    level.command('up',25)
                    self.state=state
                    level.command('get')
            self.assertTrue(level.retired)
            self.assertTrue(self.sink.muted)
            self.assertNotIn(('_enadev','Speaker'),self.events)
            self.assertEqual(self.events[-1],('_verb','Inactive'))

    def test_wrong_control(self):
        for name, mode in [('controlC2',os.O_RDWR),('controlC2',os.O_PATH),
                           ('controlC0',os.O_RDONLY),('pcmC2D0p',os.O_RDONLY)]:
            fd=os.open(self.directory/name,mode)
            try:
                with self.assertRaises(ValueError):
                    with plan.jack_reader(self.root,self.profile,fd,lambda f:0) as read:
                        read()
            finally:
                os.close(fd)

    def test_replacement(self):
        def read(fd):
            node=self.directory/'controlC2'
            node.rename(self.directory/'old')
            node.touch()
            return 0
        with plan.jack_reader(self.root,self.profile,self.fd,read) as sample:
            with self.assertRaises(ValueError):
                sample()

    def test_cleanup(self):
        for op in ('_verb','_enadev','_disdev'):
            self.failure=op
            with self.assertRaises(OSError):
                with self.route():
                    pass
            self.assertTrue(self.sink.muted)
            self.assertEqual(self.events[-1],('_verb','Inactive'))

    def test_native_reader_on_non_device(self):
        fn=jack_function(Path(os.environ['JACK_LIBRARY']))
        self.assertEqual(fn(self.fd),-1)


if __name__=='__main__':
    unittest.main()
