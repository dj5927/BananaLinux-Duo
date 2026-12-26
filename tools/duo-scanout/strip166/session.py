"""Offline, one log per engine. Never print ROM paths, titles or raw log lines."""
from pathlib import Path
import argparse,json,runpy
root=Path(__file__).resolve().parents[1]
display=runpy.run_path(str(root/'flip152/report.py'))['report']
stages=runpy.run_path(str(root/'report.py'))['summarize']

def inspect(lines):
    result=display(lines)
    result['display_seconds']=round(result['intervals']/result['weighted_display_hz'],2)
    result['complete_60s']=result['display_seconds']>=60
    # Saturn's independent stage meter cannot identify a partly paused window.
    # Do not combine its costs with the filtered display-only windows.
    if not any('duo-frame-break ' in line for line in lines):
        try:
            costs=stages(lines)
        except ValueError:
            costs=None
        if costs is not None:
            result['separate_stage_samples']=costs
    return result

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('dreamcast',type=Path)
    parser.add_argument('saturn',type=Path)
    args=parser.parse_args()
    summary={}
    for name,path in vars(args).items():
        try:
            with path.open(encoding='utf-8',errors='replace') as f:
                rows=[s for s in f if any(marker in s for marker in ('duo-frame','duo-flip ','Lite GLES:'))]
            summary[name]=inspect(rows)
        except (ValueError,OSError,OverflowError):
            summary[name]={'error':'missing or inconsistent display data'}
    print(json.dumps(summary,indent=2,allow_nan=False))
    return int(any(not x.get('complete_60s') for x in summary.values()))

if __name__=='__main__':
    raise SystemExit(main())
