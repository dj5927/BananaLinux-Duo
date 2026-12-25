import subprocess, tempfile
from pathlib import Path
with tempfile.TemporaryDirectory() as d:
 t=Path(d); (t/'etc/banana').mkdir(parents=True)
 cfg=t/'etc/banana/board'
 gpu=t/'sys/class/devfreq/5900000.gpu';gpu.mkdir(parents=True)
 (gpu/'available_governors').write_text('powersave simple_ondemand performance\n')
 for b in ['duolite','retroid-duo','retroid-duo-lite-plus']:
  cfg.write_text(b+'\n')
  ps=[]
  for idx,top in [(0,1804800),(4,2016000),(7,2600000)]:
   p=t/('sys/devices/system/cpu/cpufreq/policy'+str(idx));p.mkdir(parents=True,exist_ok=True);ps.append(p)
   for k,v in dict(cpuinfo_min_freq=300000,scaling_max_freq=top,scaling_available_governors='performance powersave schedutil',scaling_available_frequencies=f'{top} {top//2} 300000').items():
    (p/k).write_text(str(v)+'\n')
  script=(Path(__file__).resolve().parents[2]/'system/rootfs/usr/bin/banana-perf').read_text().replace('/sys/',str(t)+'/sys/').replace('/etc/banana/',str(t)+'/etc/banana/')
  for mode,gov in [('steady','schedutil'),('performance','performance'),('ui','schedutil'),('balanced','schedutil')]:
   subprocess.run(['sh','-c',script,'perf',mode],check=True)
   for p in ps:
    assert (p/'scaling_governor').read_text().strip()==gov
    assert int((p/'scaling_min_freq').read_text())==(int((p/'scaling_max_freq').read_text())//2 if mode=='steady' else 300000)
   assert (gpu/'governor').read_text().strip()==('performance' if mode=='performance' else 'simple_ondemand')
  print(b,'3x policy transitions PASS')
