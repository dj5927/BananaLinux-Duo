#!/usr/bin/env python3
import hashlib, json, pathlib, re, subprocess, sys
def run(*args):return subprocess.check_output(args,text=True)
def inspect(p):
    p=pathlib.Path(p);d=run('readelf','-d',str(p));s=run('readelf','--dyn-syms','--wide',str(p))
    names=[]
    for line in s.splitlines():
        cols=line.split()
        if len(cols)>=8 and cols[0].endswith(':') and cols[6]!='UND' and cols[4] in ('GLOBAL','WEAK') and cols[5]=='DEFAULT':names.append((cols[3],cols[4],cols[7]))
    names=sorted(set(names))
    return dict(bytes=p.stat().st_size,sha256=hashlib.sha256(p.read_bytes()).hexdigest(),needed=re.findall(r'\(NEEDED\).*?\[(.*?)\]',d),soname=re.findall(r'\(SONAME\).*?\[(.*?)\]',d),rpath=bool(re.search(r'\((?:RPATH|RUNPATH)\)',d)),exports=names)
old,new=map(inspect,sys.argv[1:3]);assert old['exports']==new['exports'] and len(old['exports'])==839,len(old['exports'])
for key in ('needed','soname','rpath'):assert old[key]==new[key],key
exports=old.pop('exports');new.pop('exports');print(json.dumps(dict(old=old,new=new,exports_equal=len(exports)),indent=2))
