"""ARM64 PipeWire file sink behind the actual host-side jack restart path."""
import array
from contextlib import contextmanager,ExitStack
import os
from pathlib import Path
import runpy
import subprocess as sp
import sys
import time
import unittest
from unittest.mock import patch
base=Path(__file__).resolve().parent.parent
sys.path[:0]=[str(base/p) for p in ('broker126','restart153','graph')]
import restart,server
from level import muted_config
import ctypes,broker
sys.path.insert(0,str(base/"graph/eliza109"))
import route
ctx=runpy.run_path(str(base/"graph/eliza109/test-route.py"))
plan=ctx["plan"]
library=Path(os.environ["FAKE_LIBRARY"])
simulate=ctypes.CDLL(str(library)).simulate
simulate.argtypes=[ctypes.c_int]*3
simulate.restype=None
root=Path(os.environ['GRAPH_ROOT'])
stage=root/'usr/lib/banana/sm-audio-test'
lib=stage/'usr/lib'
share=stage/'usr/share'
work=root.parent
probe=work/'probe'

def setup(t):
    t.mkdir()
    rt=t/'rt'
    rt.mkdir(mode=0o700)
    config=(base.parent.parent/'duo-audio/front.conf').read_text()
    config=config.replace('period-size = 1024','period-size = 960').replace('headroom = 512','headroom = 960')
    config=config.replace('node.pause-on-idle = false','node.pause-on-idle = false\n        node.always-process = true')
    (t/'sink.conf').write_text(muted_config(config))
    pcm=t/'output.raw'
    pcm.touch(exist_ok=False)
    (t/'server.conf').write_text('pcm.!default { type file slave.pcm { type null } file "'+str(pcm)+'" format "raw" }\n')
    (t/'client.conf').write_text('pcm.!default { type pipewire server "banana-front" playback_node "banana-local" }\n')
    env=dict(PATH='/usr/bin:/bin',HOME=str(t),LC_ALL='C',
        XDG_STATE_HOME=str(t/'state'),XDG_CONFIG_HOME=str(t),XDG_RUNTIME_DIR=str(rt),
        PIPEWIRE_RUNTIME_DIR=str(rt),PIPEWIRE_REMOTE='banana-front',
        PIPEWIRE_CONFIG_DIR=str(share/'pipewire'),PIPEWIRE_MODULE_DIR=str(lib/'pipewire-0.3'),
        SPA_PLUGIN_DIR=str(lib/'spa-0.2'),WIREPLUMBER_CONFIG_DIR=str(share/'wireplumber'),
        WIREPLUMBER_DATA_DIR=str(share/'wireplumber'),WIREPLUMBER_MODULE_DIR=str(lib/'wireplumber-0.5'),
        ALSA_PLUGIN_DIR=str(lib/'alsa-lib'),ALSA_CONFIG_PATH=str(t/'server.conf'),
        DBUS_SESSION_BUS_ADDRESS='unix:path='+str(t/'nosession'),DBUS_SYSTEM_BUS_ADDRESS='unix:path='+str(t/'nosystem'))
    ld=':'.join(map(str,[lib,root/'usr/lib',root/'lib']))
    guest=t/'guest'
    (guest/'run/banana').mkdir(parents=True)
    (guest/'lib').symlink_to(root/'lib')
    def cmd(name,*params):
        return ['qemu-aarch64','-cpu','cortex-a53','-L',str(guest),'-E','LD_LIBRARY_PATH='+ld,
                str(stage/'usr/bin'/name),*params]
    env['TEST_PRIME']='1'
    return cmd,env,pcm

class Test(ctx['Routes']):
    def test_graph(self):
        self.profile=os.environ["BOARD_TEST"]
        initial=int(self.profile=="retroid-duo-lite-plus")
        self.identity(self.profile)
        closed=[]
        @contextmanager
        def acquire(gen):
            self.assertEqual(closed,list(range(gen)))
            simulate(initial^gen,0,0)
            t=work/('run'+str(gen))
            cmd,env,pcm=setup(t)
            with ExitStack() as stack:
                fd=os.open(self.directory/'controlC2',os.O_RDONLY|os.O_NONBLOCK)
                r,w=os.pipe2(os.O_NONBLOCK)
                pin=os.open(pcm,os.O_PATH|os.O_NOFOLLOW)
                for f in (fd,r,w,pin):stack.callback(os.close,f)
                os.write(w,bytes([gen,255]))
                def start(config,node,check):
                    def validate(ref):
                        check(node)
                        if not os.path.samestat(os.fstat(ref),pcm.lstat()):
                            raise ValueError('wrong capture file')
                    return server.attach(cmd,env,t,pin,validate)
                def play(ident):
                    sp.run(cmd(probe,str(ident),'4800'),check=True,timeout=15,
                           env=dict(env,ALSA_CONFIG_PATH=str(t/'client.conf')))
                    time.sleep(.2)
                def dispatch(level):
                    self.assertEqual(os.read(r,1),bytes([gen]))
                    self.assertEqual(level.command('get'),0)
                    play(3)
                    level.command('set',100)
                    play(gen+1)
                    if not gen:simulate(1-initial,1,0)
                    return not gen
                yield fd,r,self.mixer,start,dispatch
                self.assertEqual(os.read(r,1),b'\xff')
            data=array.array('h',pcm.read_bytes())
            active=[(x,y) for x,y in zip(data[::2],data[1::2]) if max(abs(x),abs(y))>5]
            self.assertEqual(len(active),4800)
            indices=[i for i in range(0,len(data),2) if max(abs(data[i]),abs(data[i+1]))>5]
            self.assertEqual(indices[-1]-indices[0],9598,'gap in active cue')
            for i,(x,y) in enumerate(active):
                val=(gen+1)*3000+(900 if i==0 else 500 if i==4799 else 0)
                if i//24%2:val=-val
                self.assertLessEqual(abs(x-val),5)
                self.assertLessEqual(abs(y+val//2),5)
            closed.append(gen)
            print('PASS generation',gen,'4800 stereo frames and both edges',flush=True)
        children=[]
        popen=sp.Popen
        def track(args,**kwargs):
            if any(Path(str(arg)).name in ('pipewire','wireplumber') for arg in args):
                if any(Path(str(arg)).name=='pipewire' for arg in args):
                    self.assertTrue(all(c.poll() is not None for c in children))
                child=popen(args,**kwargs)
                children.append(child)
                return child
            return popen(args,**kwargs)
        with patch.object(sp,'Popen',track):
            result=restart.run(broker,plan,route,library,self.root,self.profile,acquire)
        self.assertEqual(len(children),4)
        self.assertTrue(all(c.poll() is not None for c in children))
        print('PASS four audio processes reaped across two generations')
        self.assertEqual((result,closed),(1,[0,1]))

if __name__=='__main__':
    unittest.main(defaultTest='Test.test_graph',verbosity=2)
