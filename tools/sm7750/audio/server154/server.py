"""Own one isolated playback graph for the lifetime of a pinned sink."""
import json
import os
from pathlib import Path
import subprocess as sp
import time
from guarded import open_level

def attach(cmd, env, work, pinned, validate):
    children=[]
    def retire():
        for child in reversed(children):
            if child.poll() is None:
                child.terminate()
                try:
                    child.wait(timeout=3)
                except sp.TimeoutExpired:
                    child.kill()
                    child.wait(timeout=3)

    def alive():
        validate(pinned)
        if any(p.poll() is not None for p in children):
            raise RuntimeError('playback process stopped')

    def spawn(name,*args):
        alive()
        with (work/(name+'.log')).open('xb') as out:
            children.append(sp.Popen(cmd(name,*args),env=env,stdin=sp.DEVNULL,
                                     stdout=out,stderr=out,close_fds=True))

    def query(*args):
        alive()
        return sp.run(cmd(*args),env=env,stdin=sp.DEVNULL,capture_output=True,timeout=8)

    def wait(predicate):
        deadline=time.monotonic()+25
        while time.monotonic()<deadline:
            alive()
            if predicate():return
            time.sleep(.1)
        raise TimeoutError('playback graph not ready')

    def ready():
        r=query('wpctl','inspect','@DEFAULT_AUDIO_SINK@')
        return r.returncode==0 and b'banana-local' in r.stdout

    try:
        socket=work/'rt/banana-front'
        if socket.exists() or socket.is_symlink():
            raise ValueError('new runtime directory required')
        spawn('pipewire','-c',str(work/'sink.conf'))
        wait(socket.is_socket)
        spawn('wireplumber','--profile=main-embedded')
        wait(ready)
        result=query('pw-dump')
        result.check_returncode()
        nodes=[node for node in json.loads(result.stdout)
               if node['type']=='PipeWire:Interface:Node'
               and node['info']['props'].get('media.class')=='Audio/Sink']
        if len(nodes)!=1 or nodes[0]['info']['props'].get('node.name')!='banana-local':
            raise ValueError('unexpected playback graph')
        sink=str(nodes[0]['id'])
        def invoke(op,*args):
            if (op,args)!=('set-mute',('1',)):
                alive()
            result=sp.run(cmd('wpctl',op,sink,*args),env=env,stdin=sp.DEVNULL,
                          capture_output=True,check=True,timeout=8)
            return result.stdout
        def attached():
            expected=os.fstat(pinned)
            for path in Path('/proc',str(children[0].pid),'fd').iterdir():
                try:
                    if os.path.samestat(expected,path.stat()):
                        return True
                except FileNotFoundError:
                    continue
            return False
        wait(attached)
        return open_level(children[0],pinned,validate,invoke,retire)
    except BaseException:
        retire()
        raise
