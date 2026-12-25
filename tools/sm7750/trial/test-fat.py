"""Run in a new Linux mount namespace. Only format fresh regular-file fixtures."""
import contextlib
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import time


def check(ok, reason):
    if not ok:
        raise RuntimeError(reason)


def exercise(tmp, pair, runner):
    image=tmp/'scratch.fat'
    esp=tmp/'esp'
    esp.mkdir()
    (tmp/'sm7750-test.lock').touch()
    with image.open('xb') as f:
        f.truncate(1026048*512)
    subprocess.run(['mkfs.fat','-F','16','-s','16','-n','LABTRIAL',image],
                   check=True,stdout=subprocess.DEVNULL)
    record=esp/'banana-boot-trial'
    selector=esp/'next.fixture'
    digest='a1'*32
    version='0.8.0.41'

    @contextlib.contextmanager
    def mounted(ro=False):
        options='loop,nodev,nosuid,noexec,dmask=0077,fmask=0177,'+('ro' if ro else 'rw')
        subprocess.run(['mount','-t','vfat','-o',options,image,esp],check=True)
        try:
            check(os.path.ismount(esp) and os.major(esp.stat().st_dev)==7,'unexpected mount')
            yield
        finally:
            subprocess.run(['umount',esp],check=True)
        for _ in range(60):
            if not subprocess.check_output(['losetup','-j',image]):
                break
            time.sleep(.05)
        else:
            raise RuntimeError('fixture loop not released')

    def restart():
        for p in tmp.glob('started.*'):
            p.unlink()

    def arm(count=0):
        restart()
        with mounted():
            selector.unlink(missing_ok=True)
            record.write_bytes(f'{pair[0]} {pair[1]} {version} {digest} {count}\n'.encode())

    def invoke(expected,phase='start',bits='11000',mode='ok',menu=0,ro=False):
        args=[pair,version,digest,phase,'0',bits,'0',str(menu),pair[1] if phase=="reconcile" else pair[0],mode,'0','fat-fixture']
        with mounted(ro):
            r=subprocess.run(runner+args,cwd=tmp,text=True,capture_output=True,timeout=15)
            check(r.returncode in (0,70),(r.returncode,r.stderr))
            actual=r.stdout.strip() if r.returncode==0 else 'refused'
            check(actual==expected,(expected,actual,r.stderr))
            check(not list(esp.glob('started.*')),'volatile latch persisted')

    arm()
    invoke('refused',ro=True)
    restart()
    with mounted():
        free=os.statvfs(esp)
        with (esp/'filler.bin').open('xb') as f:
            os.posix_fallocate(f.fileno(),0,free.f_bavail*free.f_frsize)
    invoke('refused')
    with mounted():
        check(record.read_bytes().endswith(b' 0\n'),'full volume advanced count')
        (esp/'filler.bin').unlink()
    restart()
    invoke('refused',mode='interrupt')
    with mounted(True):
        check(record.read_bytes().endswith(b' 0\n'),'interruption advanced count')
    restart()
    invoke('start 0')
    invoke('refused')
    restart()
    invoke('start 1')
    restart()
    invoke('restore-next')
    with mounted(True):
        check(not record.exists() and selector.read_text().startswith(pair[1]+pair[0]+" "),'wrong recovery')
    arm()
    invoke('start 0')
    invoke('confirmed','poll','11101')
    with mounted(True):
        check(not record.exists() and not selector.exists(),'failed confirmation')
    arm()
    invoke('start 0')
    invoke('restore-reboot','poll','11100',menu=180)
    with mounted(True):
        check(not record.exists() and selector.read_text().startswith(pair[1]+pair[0]+" "),'timeout recovery')
    arm(2)
    invoke('refused',mode='after-selection')
    restart()
    invoke('refused')
    with mounted(True):
        check(record.exists() and selector.read_text().startswith(pair[1]+pair[0]+" "),'commit order')
    invoke('refused','reconcile','10101')
    with mounted():
        good=selector.read_bytes()
        selector.write_bytes(good[:-2]+b'1\n')
    invoke('refused','reconcile','11101')
    with mounted():
        check(record.exists(),'mismatched recovery removed trial')
        selector.write_bytes(good)
    invoke('reconciled','reconcile','11101')
    with mounted(True):
        check(not record.exists() and selector.read_bytes()==good,'failed reconciliation')
    subprocess.run(['fsck.fat','-n',image],check=True,stdout=subprocess.DEVNULL)
    print('PASS FAT16',pair,'read-only, full disk, interrupted writes, duplicate, remount, recovery, confirmation, fsck')


if __name__=='__main__':
    os.unshare(os.CLONE_NEWNS)
    subprocess.run(['mount','--make-rprivate','/'],check=True)
    check(len(sys.argv)>1 and shutil.which('fsck.fat'),'missing runner or fsck.fat')
    runner=[str(Path(a).resolve()) if '/' in a else a for a in sys.argv[1:]]
    for pair in ('ab','ba'):
        root=Path(tempfile.mkdtemp(dir='/dev/shm'))
        try:
            exercise(root,pair,runner)
        finally:
            if not os.path.ismount(root/'esp'):
                shutil.rmtree(root)
