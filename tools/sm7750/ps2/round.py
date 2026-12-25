"""Run under uid:gid 1000:1000 with trusted private inputs."""
import os,runpy,sys,tempfile,subprocess
from pathlib import Path
assert os.geteuid()==os.getegid()==1000
Bridge=runpy.run_path(sys.argv[1])['OwnerBridge']
with tempfile.TemporaryDirectory() as folder:
    d=Path(folder)
    bridge=Bridge(d,d/'status',lambda msg:None)
    with subprocess.Popen(['qemu-aarch64','-cpu','cortex-a53',sys.argv[2],folder],
                          stdin=subprocess.PIPE,stdout=subprocess.PIPE,text=True) as child:
        assert child.stdout.readline().strip()=='ready'
        assert not bridge.running()
        (d/'ready').touch(mode=0o600)
        assert bridge.running()
        for i in range(1,33):
            cmd=child.stdout.readline().strip()
            assert cmd==f"BANANA_MENU {'PAUSE' if i%2 else 'RESUME'} {i}"
            assert bridge.command(cmd.encode())
            print('take',file=child.stdin,flush=True)
            assert child.stdout.readline().strip()=='reply'
            bridge.poll()
            assert not bridge.pending
            print('read',file=child.stdin,flush=True)
        assert child.wait(timeout=3)==0
print('PASS 16 ARM64 pause/resume cycles, real uid 1000 status files, simulated VM replies')
