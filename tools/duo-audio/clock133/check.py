"""Redirect embedded paths only in temporary script copies, never change host clocks."""
from pathlib import Path
import subprocess,sys,tempfile,hashlib

old, new, root=map(Path,sys.argv[1:])
if hashlib.sha256(old.read_bytes()).hexdigest()!='890e1e9ded6ef5328c4cca6939804e9b764d88cd346136f38c5cbdaa4078362c':
    raise ValueError('unexpected 131 script')
if old.read_text().split('esac\nCPU=')[1]!=new.read_text().split('esac\nCPU=')[1]:
    raise ValueError('legacy profile code changed')
for shell in (['sh'],['qemu-aarch64','-L',str(root),str(root/'bin/busybox'),'sh']):
    with tempfile.TemporaryDirectory() as tmp:
        d=Path(tmp)
        def write(p,v):
            p.parent.mkdir(parents=True,exist_ok=True)
            p.write_text(str(v)+'\n')
        write(d/'etc/banana/board','duolite')
        def run(profile='performance',success=True,path=new):
            s=path.read_text().replace('/sys/',str(d)+'/sys/').replace('/etc/banana/',str(d)+'/etc/banana/')
            r=subprocess.run([*shell,'-c',s,'perf',profile],capture_output=True,text=True,timeout=6)
            if r.returncode!=int(not success):
                raise ValueError((profile,r.returncode,r.stderr))
            return r.stderr
        run(path=old)
        assert 'no-gpu' in run(success=False)
        cpu=d/'sys/devices/system/cpu'
        write(cpu/'online','0-7')
        for i in (0,4):
            p=cpu/'cpufreq'/f'policy{i}'
            for key,value in dict(cpuinfo_min_freq=300000,scaling_max_freq=1400000+i*100000,
                cpuinfo_max_freq=2000000,scaling_cur_freq=900000,scaling_min_freq=300000,
                scaling_available_governors='schedutil performance powersave',scaling_governor='schedutil',
                scaling_available_frequencies='1800000 1200000 800000 300000').items():
                write(p/key,value)
        g=d/'sys/class/devfreq/5900000.gpu'
        write(g/'available_governors','simple_ondemand powersave performance')
        write(g/'governor','simple_ondemand')
        write(g/'max_freq',710000000)
        write(g/'cur_freq',390000000)
        log=run()
        for item in ('online=0-7','max_hz=710000000 cur_hz=390000000','cur_khz=900000 hw_max_khz=2000000'):
            assert item in log,log
        for profile in ('steady','ui','superdrastic','balanced','powersave','performance'):
            run(profile)
            for i in (0,4):
                q=cpu/'cpufreq'/f'policy{i}'
                assert int((q/'scaling_max_freq').read_text())==1400000+i*100000
                assert int((q/'scaling_min_freq').read_text())==((800000 if i==0 else 1200000) if profile=='steady' else 300000)
                expected={'superdrastic':'performance','performance':'performance','powersave':'powersave'}
                assert (q/'scaling_governor').read_text().strip()==expected.get(profile,'schedutil')
            assert int((g/'max_freq').read_text())==710000000
            assert (g/'governor').read_text().strip()==(profile if profile in ('performance','powersave') else 'simple_ondemand')
        run('invalid',False)
        write(g/'available_governors','simple_ondemand')
        run(path=old)
        assert 'unsupported-performance' in run(success=False)
        write(g/'available_governors','simple_ondemand performance')
        write(p/'scaling_available_governors','schedutil')
        run(path=old)
        assert 'unsupported-performance' in run(success=False)
        write(p/'scaling_available_governors','schedutil performance')
        (g/'governor').unlink()
        (g/'governor').mkdir()
        run(path=old)
        assert 'gpu-apply' in run(success=False)
        (g/'governor').rmdir()
        (g/'governor').symlink_to('/dev/null')
        assert 'gpu-apply' in run(success=False)
        print('PASS',shell[0],'six profiles, asymmetric limits, unsupported profiles, write and readback errors')
