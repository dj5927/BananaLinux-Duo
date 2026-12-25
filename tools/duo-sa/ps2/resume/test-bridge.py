import runpy,sys,tempfile
from pathlib import Path
bridge=runpy.run_path(sys.argv[1])['OwnerBridge']
for operation in (b'SAVE_STATE 1',b'LOAD_STATE 1',b'FAST_FORWARD',b'BANANA_MENU PAUSE 1',None):
    with tempfile.TemporaryDirectory() as d:
        p=Path(d)
        b=bridge(p,p/'status',lambda msg:None)
        b.admitted=True
        if operation:
            assert b.command(operation)
            old=b.req.read_bytes()
            assert b.command(b'BANANA_MENU RESUME 2')
            assert b.req.read_bytes()==old
            b.req.unlink()
            answer={b'BANANA_MENU':b'pause_ok',b'FAST_FORWARD':b'fast_on'}.get(operation.split()[0],b'ok')
            b.res.write_bytes(b'1 '+answer+b'\n')
            b.poll()
        else:assert b.command(b'BANANA_MENU RESUME 2')
        seq=b.seq
        assert b.req.read_bytes()==f'{seq} resume 1\n'.encode()
        b.req.unlink()
        for token in (3,4,2,4):
            assert b.command(f'BANANA_MENU RESUME {token}'.encode())
            assert b.seq==seq and not b.req.exists()
        b.res.write_bytes(f'{seq} resume_ok\n'.encode())
        b.poll()
        assert b.status.read_text().splitlines()[1]=='BANANA_MENU RESUME OK 4'
        assert not b.pending and not b.queued_resume
print('PASS five bridge paths')
