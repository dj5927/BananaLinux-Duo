import configparser
from pathlib import Path
import sys
import os
ROUTES={'dos':'dosbox_pure','c64':'vice_x64sc','msx':'bluemsx','zxspectrum':'fuse',
        'n64':'mupen64plus_next','fbneo':'fbneo','pico-8':'fake08'}
def replace(p,s):
    new=p.with_name(p.name+'.stage')
    with new.open('x') as out:out.write(s)
    new.chmod(p.stat().st_mode & 0o777)
    os.replace(new,p)
def change(p,old,new):
    s=p.read_text()
    if s.count(old)!=1: raise ValueError(str(p))
    replace(p,s.replace(old,new))
def load(p):
    c=configparser.ConfigParser(interpolation=None,strict=True)
    with p.open(encoding='utf-8-sig') as f:c.read_file(f)
    return c
def stage(root,reference):
    if root.resolve()==Path('/') or not (root/'etc/banana/sm7750-shared-core-prototype-scope').is_file():
        raise ValueError('private scratch root only')
    systems=root/'etc/banana/systems.conf'
    original=load(systems)
    donor=load(reference)
    entries=[]
    cases=[]
    for system,core in ROUTES.items():
        path=f'/usr/lib/libretro/{core}_libretro.so'
        lib=root/path[1:]
        if system in original or not lib.is_file() or lib.is_symlink():
            raise ValueError(system)
        with lib.open('rb') as f:h=f.read(20)
        if h[:6]!=b'\x7fELF\x02\x01' or h[16:20]!=b'\x03\x00\xb7\x00':raise ValueError(core)
        cases.append(system+':'+path)
        item=dict(donor[system])
        expected='/usr/libexec/banana/run-retroarch '+core+' %ROM%'
        if system=='pico-8':item['run']=expected
        if item['run']!=expected:raise ValueError(system)
        entries.append('['+system+']\n'+''.join(f'{k} = {v}\n' for k,v in item.items()))
    helper=root/'usr/libexec/banana/duolite-launch-hardware'
    change(helper,'          nes:/usr/lib/libretro/banananes_libretro.so|',
           '          '+'|'.join(cases)+') return 0 ;;\n          nes:/usr/lib/libretro/banananes_libretro.so|')
    session=root/'usr/libexec/banana/sm7750/beta3-owner-test-session.py'
    change(session,'for d in ("gb","gba",','for d in ('+','.join(map(repr,ROUTES))+',"gb","gba",')
    change(systems,'[bshare]','\n'.join(entries)+'\n[bshare]')
    if len(load(systems))!=len(original)+len(ROUTES):raise ValueError('count')
if __name__=='__main__':stage(*map(Path,sys.argv[1:]))
