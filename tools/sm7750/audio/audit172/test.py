"""Exercise private startup without calling mknod, opening a mixer or writing sound."""
from pathlib import Path
import os,runpy,stat,sys
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parent))
import nodes
fixture=runpy.run_path(str(Path(__file__).resolve().parents[1]/'test-playback-plan.py'))
audio=fixture['audio']

def trial(board, case):
    old=fixture['Playback']()
    old.setUp()
    try:
        old.identity(board)
        expected={k:v for k,v in old.data.items() if k in ('controlC2','pcmC2D0p','pcmC2D1p')}
        assert len(expected)==3
        for st in expected.values():st.st_mode|=0o600
        active={}
        elapsed=0
        def sleep(dt):
            nonlocal elapsed
            elapsed+=dt
        real=audio.discover
        def discover(root, model):
            if case=='timeout' or (case=='late' and elapsed<1.5):raise FileNotFoundError
            return real(root,model)
        def create(name, mode, device, dir_fd):
            assert name in expected and dir_fd==71 and mode==stat.S_IFCHR|0o600
            assert expected[name].st_rdev==device
            if case=='partial' and len(active)==2:raise OSError('injected partial publication')
            active[name]=expected[name]
            if case=='wrong':active[name].st_rdev=os.makedev(116,77)
        def unlink(name, dir_fd):
            assert dir_fd==71
            del active[name]
        def inspect(path):
            if path==old.root/'dev/snd':return old.directory
            return active[path.name]
        def info(self,name):return active[name]
        old.directory.st_uid=0
        def opened(*args,**kwargs):return 71
        if case=='wrong-board':old.identity(next(k for k in audio.PROFILES if k!=board))
        if case=='ambiguous':old.card(3,True)
        # Substitute only the directory operations in the node publisher.
        import types
        fake=types.SimpleNamespace(**vars(os))
        fake.open=opened
        fake.fstat=lambda fd:old.directory
        fake.listdir=lambda fd:['foreign'] if case=='occupied' else []
        fake.close=lambda fd:None
        fake.mknod=create
        fake.unlink=unlink
        with patch.object(nodes,'os',fake),patch.object(nodes.LocalNodes,'info',info),patch.object(audio,'discover',discover):
            err=None
            try:
                with nodes.playback_nodes(audio,old.root,board,inspect=inspect,now=lambda:elapsed,sleep=sleep) as plan:
                    assert set(active)==set(expected) and len(plan)==3
                    if case=='late':assert 1.5<=elapsed<2
                    if case=='broker':raise RuntimeError('broker exited')
                    if case=='replaced':active['controlC2'].st_ino+=1
            except (ValueError,RuntimeError,OSError) as ex:err=type(ex)
            want={'wrong-board':ValueError,'ambiguous':TimeoutError,'partial':OSError,
                  'wrong':ValueError,'broker':RuntimeError,'timeout':TimeoutError,
                  'replaced':RuntimeError,'occupied':ValueError}.get(case)
            assert err==want,(board,case,err,want)
            assert list(active)==(['controlC2'] if case=='replaced' else [])
            assert elapsed<=2
    finally:old.doCleanups()
for board in audio.PROFILES:
    for case in ('normal','late','timeout','partial','wrong','wrong-board','ambiguous','occupied','broker','replaced'):
        trial(board,case)
    print('PASS',board,'10 synthetic device lifecycles')
