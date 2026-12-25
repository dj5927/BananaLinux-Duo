"""Run the actual private supervisor protocol against a compiled polling loop."""
import os
from pathlib import Path
import runpy
import subprocess
import sys
import tempfile

controls=runpy.run_path(sys.argv[1])['PrivateControls']
with tempfile.TemporaryDirectory() as tmp:
    root=Path(tmp)
    request=root/'fps'
    ack=root/'control-ack'
    reports=[]
    monitor=controls(root,lambda phase,msg: reports.append((phase,msg)))
    env=dict(os.environ,BANANA_SATURN_FPS=str(request),BANANA_SATURN_CONTROL_ACK=str(ack))
    with subprocess.Popen(sys.argv[2:],env=env,stdin=subprocess.PIPE,stdout=subprocess.PIPE,text=True) as proc:
        def check(changed,seq):
            proc.stdin.write('x')
            proc.stdin.flush()
            line=proc.stdout.readline()
            assert line==f'{changed} {seq} {seq%2}\n',line
        try:
            for seq in range(1,33):
                assert monitor.request(b'TOGGLE_FPS')
                assert not monitor.request(b'TOGGLE_FPS')
                check(1,seq)
                monitor.poll()
                assert reports[-1]==('running','FPS on' if seq%2 else 'FPS off')
                assert not monitor.pending and not monitor.blocked
                check(0,seq)
            for invalid in ('32','0','-1','033','33x','2147483648','34',''):
                request.write_text(invalid+'\n')
                check(0,32)
                assert not ack.exists()
                request.unlink()
            request.symlink_to(root/'other')
            check(0,32)
            request.unlink()
            ack.write_text('stale')
            request.write_text('33\n')
            check(0,32)
            assert ack.read_text()=='stale'
            ack.unlink()
            request.write_text('33\n')
            check(1,33)
        finally:
            proc.stdin.close()
        assert proc.wait(timeout=3)==0
print('PASS repeated FPS on/off, busy, replay, invalid and stale replies')
