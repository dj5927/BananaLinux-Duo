"""Independent processes for each start/poll. No hardware or persistent disk."""
import concurrent.futures
from pathlib import Path
import subprocess
import sys
import tempfile

runner = [str(Path(a).resolve()) if '/' in a else a for a in sys.argv[1:]]
version = '0.8.0.41'
digest = 'ac'*32

def test(pair, root):
    record = root/'banana-boot-trial'
    selector = root/'next.fixture'
    (root/'sm7750-test.lock').touch()

    def arm(n=0):
        for latch in root.glob("started.*"):
            latch.unlink()
        selector.unlink(missing_ok=True)
        record.write_bytes(f'{pair[0]} {pair[1]} {version} {digest} {n}\n'.encode())

    def call(action='start', before=0, flags='11000', data=0, menu=0,
             selected=pair[0], mode='ok', token=digest, boot=0):
        proc = subprocess.run(runner+[pair,version,token,action,str(before),flags,
                              str(data),str(menu),selected,mode,str(boot)],cwd=root,
                              capture_output=True,text=True,timeout=10)
        assert proc.returncode in (0,70), proc
        return proc.stdout.strip() if not proc.returncode else 'refused'

    arm()
    assert call()=='start 0'
    assert call(boot=1)=='start 1'
    assert call('poll',0,flags='11101')=='refused'
    assert call(boot=2)=='restore-next'
    assert not record.exists() and selector.read_text().startswith(pair[1]+pair[0]+" ")
    arm()
    assert call(mode='interrupt')=='refused'
    assert record.read_text().endswith(' 0\n')
    assert call()=='refused'
    (root/'started.0').unlink()  # new volatile boot directory
    assert call()=='start 0'
    assert call('poll',data=899)=='wait'
    assert call('poll',data=900,mode='interrupt')=='refused'
    assert not selector.exists() and record.exists()
    assert call('poll',data=900)=='restore-next'
    arm()
    assert call()=='start 0'
    assert call('poll',flags='11100',menu=179)=='wait'
    assert call('poll',flags='11100',menu=180)=='restore-reboot'
    arm()
    assert call()=='start 0'
    assert call('poll',flags='11001')=='hold'
    assert call('poll',flags='11111',menu=180)=='restore-reboot'
    arm()
    assert call()=='start 0'
    assert call('poll',flags='11101',menu=180,token='b'*64)=='refused'
    assert call('poll',flags='11101',menu=180)=='confirmed'
    assert not record.exists() and not selector.exists()
    arm()
    assert call(flags='01000')=='hold' and call(flags='10000')=='hold'
    assert call(selected=pair[1])=='refused'
    assert call()=='start 0'
    assert call('poll',flags='10100',menu=180)=='hold'
    assert call(boot=1)=='start 1'
    assert call('poll',1,flags='11101')=='refused'
    assert call('poll',1,flags='11101',boot=1)=='confirmed'
    arm()
    good=record.read_bytes()
    for bad in [good[:-1],good+b' extra',good+b'\x00',good.replace(b' 0\n',b' 3\n'),
                good.replace(b'0.8.0.41',b'0.8.0.40'),good.replace(digest.encode(),b'A'*64)]:
        record.write_bytes(bad)
        assert call()=='refused' and record.read_bytes()==bad
    arm()
    with concurrent.futures.ThreadPoolExecutor(2) as pool:
        results=list(pool.map(lambda _:call(),range(2)))
    assert sorted(results)==['refused','start 0']
    assert call(boot=1)=='start 1'
    assert call(boot=2)=='restore-next'
    record.write_bytes(good)
    assert call()=='refused'
    print('PASS',pair,'restart, thresholds, failed data, token, interrupted write, concurrent lock, malformed record')

for pair in ('ab','ba'):
    with tempfile.TemporaryDirectory(dir='/dev/shm') as tmp:
        test(pair, Path(tmp))
