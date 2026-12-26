"""Summarize contiguous policy intervals without attributing a cause to a cap."""
import json
import sys
from statistics import median


def policy(data):
    cpus=tuple((k,v['cores'],v['governor'],v['floor_khz'],v['limit_khz'],v['hardware_max_khz'])
               for k,v in sorted(data['cpu'].items()))
    gpus=tuple((v['governor'],v['limit_hz'],v['table_max_hz']) for v in data['gpu'])
    return data['online'],cpus,gpus


def stats(values):
    samples=[n for n in values if type(n) is int and n>0]
    if not samples:
        return None
    return dict(n=len(samples),low=min(samples),median=median(samples),high=max(samples))


def below(limit,maximum):
    if not limit or not maximum:
        return None
    return limit<maximum


def report(rows):
    first=rows[0]
    output=dict(start_ms=first['elapsed_ms'],end_ms=rows[-1]['elapsed_ms'],
                samples=len(rows),online=first['online'],cpu={},gpu=[])
    for name,v in first['cpu'].items():
        output['cpu'][name]=dict(
            cores=v['cores'],governor=v['governor'],limit_khz=v['limit_khz'],
            hardware_max_khz=v['hardware_max_khz'],floor_khz=v['floor_khz'],
            below_hardware_max=below(v['limit_khz'],v['hardware_max_khz']),
            policy_khz=stats(row['cpu'][name]['policy_khz'] for row in rows),
            measured_khz=stats(row['cpu'][name]['measured_khz'] for row in rows))
    for index,v in enumerate(first['gpu']):
        output['gpu'].append(dict(
            governor=v['governor'],limit_hz=v['limit_hz'],table_max_hz=v['table_max_hz'],
            below_table_max=below(v['limit_hz'],v['table_max_hz']),
            current_hz=stats(row['gpu'][index]['current_hz'] for row in rows)))
    return output


def intervals(samples):
    rows=[]
    for data in samples:
        if rows:
            gap=data['elapsed_ms']-rows[-1]['elapsed_ms']
            if gap<=0 or gap>1000 or policy(data)!=policy(rows[-1]) or len(rows)>=1800:
                yield report(rows)
                rows=[]
        rows.append(data)
    if rows:
        yield report(rows)


if __name__=='__main__':
    for result in intervals(json.loads(line) for line in sys.stdin if line.strip()):
        print(json.dumps(result,ensure_ascii=False))
