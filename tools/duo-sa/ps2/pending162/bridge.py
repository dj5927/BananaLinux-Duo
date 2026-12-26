"""Test installed wrappers with temporary control files and a simulated VM."""
from pathlib import Path
from itertools import product
import runpy,subprocess,tempfile

if not __debug__:
    raise RuntimeError("assertions required")

for root,member in [('/mnt/g/Duo-Front-raw-cache18/root-Flip152.squashfs','run-owner-armsx2'),
                    ('sm155/A.sqfs','sm7750/ps2/supervisor.py')]:
    with tempfile.TemporaryDirectory(dir='/dev/shm') as stage:
        source=Path(stage)/'launcher'
        source.write_bytes(subprocess.check_output(['unsquashfs','-cat',root,'usr/libexec/banana/'+member]))
        lib=runpy.run_path(str(source))
        count=0
        for delay,result,retry in product((.001,.3,2.6,8.6,46.),('pause_ok','failed','blocked'),(False,True)):
            with tempfile.TemporaryDirectory(dir=stage) as d:
                work=Path(d)
                now=0.
                status=work/'status'
                b=lib['OwnerBridge'](work,status,lambda line:None,clock=lambda:now)
                (work/'ready').touch()
                (work/'control-caps').write_bytes(lib['OWNER_CAPS'])
                assert b.running()
                assert b.command(b'BANANA_MENU PAUSE 1')
                assert b.req.read_bytes()==b'1 pause 1\n'
                b.req.unlink()
                assert b.command(b'BANANA_MENU RESUME 2')
                assert not b.req.exists()
                now=delay
                b.poll()
                assert not b.req.exists()
                if retry:
                    assert b.command(b'BANANA_MENU RESUME 3')
                b.res.write_text('1 '+result+'\n')
                b.poll()
                assert b.req.read_bytes()==b'2 resume 1\n'
                b.req.unlink()
                if retry:
                    assert b.command(b'BANANA_MENU RESUME 4')
                b.res.write_text('1 pause_ok\n')
                b.poll()
                assert b.pending and not b.req.exists()
                b.res.write_text('2 resume_ok\n')
                b.poll()
                ack=b'BANANA_MENU RESUME OK '+(b'4' if retry else b'2')
                assert status.read_bytes().splitlines()[1]==ack
                assert b.seq==2 and not b.pending and not b.queued_resume
                count+=1
        print('PASS',root,count,'late VM and canceled pause sequences')
