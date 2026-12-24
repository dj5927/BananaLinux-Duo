#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Verify the exact package-only graph, selected notices and ARM64 ELF.
No emulation, boot artifacts, runtime admission, publishing or OTA.
"""
import argparse,hashlib,json,re,subprocess
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
PKG=ROOT/'buildroot/package/banana-peel-native'
NAME='banana-peel-native'
def sha(p):return hashlib.file_digest(p.open('rb'),'sha256').hexdigest()
def graph(path):
    graph=json.loads(path.read_text());seen=set()
    def visit(k):
        if k in seen:return
        seen.add(k)
        for d in graph[k].get('dependencies',[]):visit(d)
    visit(NAME)
    norm={}
    for k in sorted(seen):
        x=graph[k]
        norm[k]={k2:x.get(k2) for k2 in ('type','version','licenses','license_files','redistributable','virtual','install_target','install_staging','install_images')}
        norm[k]['dependencies']=sorted(x.get('dependencies',[]))
        norm[k]['downloads']=sorted([{'source':d['source'],'uris':sorted(d.get('uris',[]))} for d in x.get('downloads',[])],key=lambda d:d['source'])
    expected=json.loads((PKG/'graph-lock.json').read_text())
    if norm!=expected:
        differences=[k for k in sorted(set(norm)|set(expected)) if norm.get(k)!=expected.get(k)]
        raise ValueError('Peel recursive graph changed: '+', '.join(differences))
    if set(graph)-seen-{'target-finalize','host-finalize'}:
        # Buildroot default skeleton/target helpers can occur outside the
        # explicit closure; any other user package activation is rejected.
        extra=set(graph)-seen
        if any(k.startswith(('banana-','linux','qcom-','mesa3d-panfrost','rockchip-')) for k in extra):
            raise ValueError('Unexpected extra firmware/package targets')
    x=norm[NAME]
    assert not x['redistributable'] and not x['install_target'] and not x['install_staging'] and not x['install_images']
    print('PASS exact recursive graph',len(seen),'packages')
def check_notices(stage):
    expected={}
    for line in (PKG/'banana-peel-native.hash').read_text().splitlines():
        if line.startswith('sha256 '):
            _,digest,path=line.split()
            if path.startswith(('notices/','opengl/')):expected[path]=digest
    assert len(expected)==40
    for path,digest in expected.items():
        f=stage/path
        if not f.is_file() or sha(f)!=digest:raise ValueError('Wrong source notice '+path)
    # These are selected actual notices, not a redistribution clearance.
    print('PASS selected notice SHA256',len(expected))
    evidence=json.loads((stage/'donor-tree-proof.json').read_text())
    assert evidence['proven']=={
      'common':'c5a9b4799e57a94313d0fb8544c9cc177bb26fac402f2ae620e1212c449a0dee',
      'opengl':'ba201b4465caa621fc64981bafcd90bde9c9d14b9eb38226a0436c6a89264ec5',
      'vulkan':'8b72981b24458311aac07c82dd5eb987a46e41940a657a06ca33745887bdb408'}
    selection=json.loads((stage/'source-selection.json').read_text())
    assert len(selection['selected_files'])==12888
    for v in ('opengl','vulkan'):
        d=stage/v/'src/citra_libretro/citra_libretro.cpp'
        assert 'if (banana_compile_only) { (void)info; return false; }' in d.read_text()
    for p in ('library.cpp','front/peel.c','r25.2/cia/peel-cia.c'):
        assert 'if (banana_compile_only) { return 78; }' in (stage/'frontend/standalone'/p).read_text()
    # The source-only proof does not distribute any original donor data.
    deny={'.3ds','.3dsx','.cia','.rom','.cdc','.ttf','.otf','.png','.wav','.mp3','.ogg','.flac','.bin'}
    if any(p.is_file() and p.suffix.lower() in deny for root in ('opengl','vulkan','frontend/standalone','frontend/profile','frontend/banana','frontend/mesa','frontend/zest') for p in (stage/root).rglob('*')):
        raise ValueError('Unexpected withheld asset in source stage')
    print('PASS source reconstruction and no-runtime source guards')
def elves(stage,readelf):
    for p in ('opengl-build/bin/Release/azahar_libretro.so','vulkan-build/bin/Release/azahar_libretro.so',
              'frontend/build/library','frontend/build/peel','frontend/build/peel-cia'):
        f=stage/p
        hd=f.open('rb').read(20)
        if len(hd)!=20 or hd[:6]!=b'\x7fELF\x02\x01' or hd[18:20]!=b'\xb7\x00':
            raise ValueError('Not AArch64 target ELF '+p)
        needed=subprocess.check_output([str(readelf),'-dW',str(f)],text=True)
        if re.search(r'\((?:RPATH|RUNPATH)\)',needed):raise ValueError('Unexpected embedded search path '+p)
        if p.endswith('.so'):
            syms=subprocess.check_output([str(readelf),'--dyn-syms','-W',str(f)],text=True)
            for symbol in ('retro_load_game','peel_state_v1'):
                if not re.search(r'\b'+symbol+r'\b',syms):raise ValueError('Missing expected core export '+symbol)
        print('PASS AArch64 ELF',p,f.stat().st_size,sha(f))
        print('\n'.join(line for line in needed.splitlines() if '(NEEDED)' in line))
a=argparse.ArgumentParser(description=__doc__)
a.add_argument('phase',choices=('graph','notices','compile'))
a.add_argument('path',type=Path)
a.add_argument('--readelf',type=Path)
x=a.parse_args()
if x.phase=='graph':graph(x.path)
elif x.phase=='notices':check_notices(x.path)
else:
    if not x.readelf or not x.readelf.is_file():raise ValueError('Explicit target readelf required')
    check_notices(x.path);elves(x.path,x.readelf)
