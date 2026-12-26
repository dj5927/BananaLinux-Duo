from pathlib import Path
from tempfile import TemporaryDirectory
from sample import snapshot

with TemporaryDirectory() as d:
    root=Path(d)
    assert snapshot(root)==dict(online=None,cpu={},gpu=[])
    def put(dir,**fields):
        dir.mkdir(parents=True,exist_ok=True)
        for k,v in fields.items():
            (dir/k).write_text(str(v)+'\n')
    cpu=root/'devices/system/cpu'
    put(cpu,online='0-3,6-7')
    put(cpu/'cpufreq/policy0',affected_cpus='0 1 2 3',scaling_max_freq=1400000,
        scaling_cur_freq=1200000,cpuinfo_max_freq=1800000,scaling_governor='performance')
    put(cpu/'cpufreq/policy6',cpuinfo_cur_freq=1750000,scaling_governor='schedutil')
    put(cpu/'cpufreq/policyX',cpuinfo_cur_freq=1)
    gpu=root/'class/devfreq/5900000.gpu'
    put(gpu,cur_freq=400000000,available_frequencies='710000000 950000000 400000000 ',
        governor='simple_ondemand',max_freq=710000000)
    put(root/'class/devfreq/other',cur_freq=2)
    s=snapshot(root)
    assert s['online']=='0-3,6-7' and len(s['cpu'])==2 and len(s['gpu'])==1
    assert s['cpu']['policy0']['measured_khz'] is None
    assert s['cpu']['policy0']['policy_khz']==1200000
    assert s['cpu']['policy6']['measured_khz']==1750000
    assert s['gpu'][0]==dict(current_hz=400000000,table_max_hz=950000000,
                             limit_hz=710000000,governor='simple_ondemand')
    put(gpu,cur_freq='N/A',max_freq='unknown',available_frequencies='-1')
    assert snapshot(root)['gpu'][0]==dict(current_hz=None,table_max_hz=None,
                                        limit_hz=None,governor='simple_ondemand')
    print('PASS sparse cores, limits, missing telemetry and GPU table ordering')

from summary import intervals
from copy import deepcopy
samples=[]
for i,ms in enumerate((0,500,1000,1500,3500,4000)):
    row=deepcopy(s)
    row['elapsed_ms']=ms
    if i>=2:
        row['gpu'][0]['limit_hz']=950000000
    if i==5:
        row['online']='0-3'
    row['gpu'][0]['current_hz']=None if i==1 else 400000000
    samples.append(row)
runs=list(intervals(samples))
assert [r['samples'] for r in runs]==[2,2,1,1]
assert runs[0]['gpu'][0]['below_table_max'] and not runs[1]['gpu'][0]['below_table_max']
assert runs[0]['gpu'][0]['current_hz']['n']==1
assert runs[0]['cpu']['policy0']['below_hardware_max']
assert runs[0]['cpu']['policy0']['measured_khz'] is None
assert runs[0]['cpu']['policy6']['below_hardware_max'] is None
print('PASS policy intervals, missing samples, offline cores and gaps')
