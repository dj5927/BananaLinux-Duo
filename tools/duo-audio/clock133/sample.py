"""Read-only, bounded CPU/GPU sampler for one handheld validation run."""
import argparse
import json
from pathlib import Path
import re
import time


def read(path, pattern=r'[0-9]+'):
    try:
        with path.open('r',encoding='ascii') as stream:
            value=stream.read(512).strip()
        return value if re.fullmatch(pattern,value) else None
    except (OSError,UnicodeError):
        return None


def number(path):
    value=read(path)
    return int(value) if value is not None and len(value)<=18 else None


def snapshot(root):
    base=root/'devices/system/cpu'
    cpus={}
    for p in sorted((base/'cpufreq').glob('policy*')):
        if not re.fullmatch('policy[0-9]{1,3}',p.name):
            continue
        cpus[p.name]=dict(cores=read(p/'affected_cpus',r'[0-9, -]+'),
                          governor=read(p/'scaling_governor',r'[a-zA-Z0-9_-]+'),
                          policy_khz=number(p/'scaling_cur_freq'),
                          measured_khz=number(p/'cpuinfo_cur_freq'),
                          floor_khz=number(p/'scaling_min_freq'),
                          limit_khz=number(p/'scaling_max_freq'),
                          hardware_max_khz=number(p/'cpuinfo_max_freq'))
    gpus=[]
    for p in sorted((root/'class/devfreq').glob('*.gpu')):
        table=read(p/'available_frequencies',r'[0-9 ]+')
        rates=[int(v) for v in table.split() if len(v)<=18] if table else []
        gpus.append(dict(governor=read(p/'governor',r'[a-zA-Z0-9_-]+'),
                         current_hz=number(p/'cur_freq'),limit_hz=number(p/'max_freq'),
                         table_max_hz=max(rates,default=None)))
    return dict(online=read(base/'online',r'[0-9,-]+'),cpu=cpus,gpu=gpus)


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--seconds',type=int,default=180)
    args=parser.parse_args()
    if not 1<=args.seconds<=900:
        parser.error('seconds must be 1..900')
    start=time.monotonic()
    for i in range(args.seconds*2):
        delay=start+i*0.5-time.monotonic()
        if delay>0:
            time.sleep(delay)
        elif delay < -0.5:
            continue
        sample=snapshot(Path('/sys'))
        sample.update(elapsed_ms=round(1000*(time.monotonic()-start)),unix_ms=time.time_ns()//1000000)
        print(json.dumps(sample,separators=(',',':')),flush=True)


if __name__=='__main__':
    main()
