#!/usr/bin/env python3
"""Synthetic target-only closure fixtures; no actual target executable run."""
import importlib.util
import struct
import tempfile
from pathlib import Path

helper=Path(__file__).resolve().parents[1]/'duolite/qualify-ppsspp202-rpath.py'
spec=importlib.util.spec_from_file_location('ppsspp_rpath',helper)
m=importlib.util.module_from_spec(spec)
spec.loader.exec_module(m)

def fixture(base,path_value=None,missing=False,machine=183,duplicate=False,
            core_path=False,changed=False):
    root=base/'target'
    staging=base/'staging/usr/lib'
    staging.mkdir(parents=True)
    libs=root/'usr/lib'
    (libs/'libretro').mkdir(parents=True)
    (root/'lib').mkdir()
    names=['ppsspp_libretro.so','libX11.so.6','libxcb.so.1','libXau.so.6']
    paths=[libs/'libretro'/names[0],*(libs/n for n in names[1:])]
    table={}
    for i,(name,p) in enumerate(zip(names,paths)):
        if missing and i==3:
            continue
        p.write_bytes(b"\x7fELF\x02\x01"+b"\0"*10+struct.pack("<HH",3,machine if i==3 else 183))
        table[p.resolve()]=f'(SONAME) Library soname: [{name}]\n'
        if i<3:
            table[p.resolve()]+=f'(NEEDED) Shared library: [{names[i+1]}]\n'
    wanted=str(staging) if path_value is None else path_value
    if wanted=='repeat':
        wanted=str(staging)+':'+str(staging)
    table[paths[0 if core_path else 2].resolve()]+=f'(RPATH) Library rpath: [{wanted}]\n'
    if duplicate:
        (root/'lib'/names[3]).write_bytes(paths[3].read_bytes())
    stripped=[]
    def strip(_patch,p):
        stripped.append(p.name)
        table[p]='\n'.join(line for line in table[p].splitlines() if '(RPATH)' not in line)+'\n'
        if changed:
            table[p]+='(NEEDED) Shared library: [inj.so]\n'
        p.write_bytes(p.read_bytes()+b'changed')
    return root,staging,table,strip,stripped

with tempfile.TemporaryDirectory() as tmp:
    for i,(kw,success) in enumerate([
        ({},True),({'path_value':'repeat'},True),({'path_value':'/host/lib'},False),
        ({'path_value':'$ORIGIN'},False),({'path_value':''},False),({'missing':True},False),
        ({'machine':62},False),({'duplicate':True},False),({'core_path':True},False),
        ({'changed':True},False),
    ]):
        root,staging,table,strip,stripped=fixture(Path(tmp)/str(i),**kw)
        try:
            count=m.inspect_and_fix(root,staging,None,[],read=table.__getitem__,strip=strip)
        except ValueError:
            assert not success,(kw,'unexpected refusal')
            if 'changed' not in kw:
                assert not stripped,(kw,'mutated before preflight refusal')
        else:
            assert success and count==4 and stripped==['libxcb.so.1'],(kw,count,stripped)
print('PASS 10 synthetic PPSSPP target closure fixtures')
