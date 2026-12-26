"""Exercise the shipped PS2 bridges with a simulated VM and a monotonic clock."""
from pathlib import Path
import os,runpy,subprocess as sp,tempfile
here=Path(__file__).resolve().parent
for model,root,launcher,src,uid in [
    ('lite','/mnt/g/Duo-Front-raw-cache18/root-Entry142.squashfs','run-owner-armsx2','ui142/src',0),
    ('shared','sm139/A.sqfs','sm7750/ps2/supervisor.py','sm137-release/ui/src',1000)]:
    with tempfile.TemporaryDirectory() as tmp:
        d=Path(tmp)
        binary=d/'session'
        sp.run(['g++','-std=c++17','-I',src,here/'session.cpp','-o',binary],check=True)
        path=d/'bridge'
        path.write_bytes(sp.check_output(['unsquashfs','-cat',root,'usr/libexec/banana/'+launcher]))
        lib=runpy.run_path(str(path))
        status=d/'status'
        bridge=lib['OwnerBridge'](d,status,lambda msg:None)
        cmd=[binary,status,str(uid)]
        old=sp.check_output(cmd+['original']).splitlines()
        assert old==[b'BANANA_MENU PAUSE 1',b'BANANA_MENU RESUME 2',b'RECOVERY'],old
        for msg in old[:2]:
            assert bridge.command(msg) and not bridge.req.exists() and not bridge.pending
        print(model,'baseline dropped two requests, recovery after 8503ms')
        b=lib['OwnerBridge'](d,status,lambda msg:None)
        with sp.Popen(cmd,stdin=sp.PIPE,stdout=sp.PIPE,text=True) as proc:
            def step(op,expected='OK',owner=uid):
                if status.exists():os.chown(status,owner,-1)
                print(op,file=proc.stdin,flush=True)
                got=proc.stdout.readline().strip()
                assert got==expected,(op,expected,got)
            step('wait')
            b.report('starting')
            for _ in range(24):step('wait')
            (d/'ready').touch()
            b.report('running')
            assert not b.running()
            step('wait')
            # A running framebuffer is not an admission receipt.
            for invalid in (b"running\n\nBANANA_SA_CAPS_V1:quit,save\n",
                            b"failed\n\n"+lib['OWNER_CAPS'],
                            b"starting\n\n"+lib['OWNER_CAPS'],
                            b"running\n\n"+lib['OWNER_CAPS']+b"extra\n"):
                status.write_bytes(invalid)
                step('wait')
            status.write_bytes(b"running\n\n"+lib['OWNER_CAPS'])
            status.chmod(0o666)
            step('wait')
            status.chmod(0o600)
            assert not b.req.exists()
            (d/'control-caps').write_bytes(lib['OWNER_CAPS'])
            assert b.running()
            step('wait',owner=1000-uid)
            step('cancel')
            assert not b.req.exists()
            for i,op in enumerate(['pause','resume']*4,1):
                line=f'BANANA_MENU {op.upper()} {i}'
                step('open' if op=='pause' else 'close',line)
                assert b.command(line.encode())
                assert b.req.read_text()==f'{i} {op} 1\n'
                b.req.unlink()
                if op=='pause':
                    b.report('running',f'BANANA_MENU PAUSE OK {i+1}')
                    step('stale')
                b.res.write_text(f'{i} {op}_ok\n')
                b.poll()
                step('paused' if op=='pause' else 'resumed')
            proc.stdin.close()
            assert proc.wait(timeout=3)==0
        print('PASS',model,'cold boot, owner, cancellation, stale replies, four handoffs')
