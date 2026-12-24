#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Prove actual code patch application and donor whole-tree hashes without
extracting unrelated asset/data files. Hash untouched archive members only;
this is not a complete compilable/legal closure or runtime artifact.
"""
from pathlib import Path
import shutil,tarfile,hashlib,subprocess,re,json
root=Path('donor-approved-text/test-device')
base=Path('official-base-source.tar.gz')
work=Path('core-patch-proof-v4');work.mkdir()
def sha(b):return hashlib.sha256(b).hexdigest()
def series(dir):return [dir/x for x in (dir/'series').read_text().splitlines() if x]
p=root/'patches/core'
common=series(p);gl=series(p/'opengl');dynamic=p/'dynamic/dynamic-scaling.patch'
vk=[root/'vulkan/core-0300-vulkan.patch',dynamic,root/'vulkan/auto-scale.patch']
copies_common={root/'lcd/peel_lcd.h':'src/video_core/peel_lcd.h',
 root/'state/peel_state_core.inc':'src/citra_libretro/peel_state_core.inc',
 root/'state/peel_state_stream.h':'src/citra_libretro/peel_state_stream.h',
 root/'r29/shared-font.h':'src/core/hle/service/apt/shared-font.h'}
copies_dynamic={root/'play-card/peel_dynamic.h':'src/video_core/peel_dynamic.h'}
copies_vk={root/'vulkan/peel_vk_scale.h':'src/video_core/renderer_vulkan/peel_vk_scale.h'}
targets=set((*copies_common.values(),*copies_dynamic.values(),*copies_vk.values()))
for f in [*common,*gl,dynamic,*vk]:
 for m in re.finditer(r'^diff --git a/(\S+) b/(\S+)$',f.read_text(),re.M):
  targets.update(m.groups())
 for m in re.finditer(r'^(?:--- a/|\+\+\+ b/)(\S+)',f.read_text(),re.M): targets.add(m.group(1))
assert all(Path(t).suffix in {'.cpp','.h','.inc','.txt'} and not any(k in t for k in ('romfs.h','keyblob','assets/')) for t in targets)
rows={};allhash={};base_dir=work/'common';base_dir.mkdir()
with tarfile.open(base,'r:gz') as tar:
 for m in tar:
  name=m.name.removeprefix('./')
  if m.isfile():
   f=tar.extractfile(m)
   # Only explicit patch targets/manifest code will be retained.
   if name.startswith('core/') and name[5:] in targets:
    b=f.read();b.decode('utf8');assert b'\0' not in b
    path=base_dir/name[5:];path.parent.mkdir(parents=True,exist_ok=True);path.write_bytes(b)
    h=sha(b)
   else:h=hashlib.file_digest(f,'sha256').hexdigest()
   allhash[name]=h
   if name.startswith('core/'):rows[name[5:]]=h
  elif m.isdir() and name.startswith('core/') and name!='core/':rows[name[5:]]='dir'
  elif name.startswith('core/'):raise ValueError("Unexpected link/type "+name)
# Read actual text manifests; verify same checks that donor build.py performs.
with tarfile.open(base,'r:gz') as tar:
 for where,manifest in [('core','r24u/core-after.sha256'),('front','r22/front-after.sha256')]:
  s=tar.extractfile('./'+manifest).read().decode()
  for l in s.splitlines():
   h,name=l.split('  ',1)
   assert allhash[where+'/'+name]==h,(where,name)
  print('PASS base',manifest,len(s.splitlines()))
def copy(pathmap,dir):
 for src,dst in pathmap.items():
  a=dir/dst;a.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(src,a)
def apply(files,dir,strict=True):
 for f in files:
  log=subprocess.run(['patch','--batch','--forward','--fuzz=0','-p1','-i',str(f.resolve())],
       cwd=dir,capture_output=True,text=True,check=True).stdout
  if strict: assert not re.search(r'^Hunk .*(offset|fuzz) ',log,re.M),log
  print('PASS exact patch',f.name)
def proof(dir,label):
 current=rows.copy()
 for target in targets:
  path=dir/target
  if path.is_file():current[target]=sha(path.read_bytes())
  else:current.pop(target,None)
 for path in dir.rglob('*'):
  rel=path.relative_to(dir).as_posix()
  if path.is_dir(): current[rel]='dir'
  elif rel not in targets:
   if not rel.endswith('.orig') or rel[:-5] not in targets:raise ValueError('Unexpected generated file '+rel)
   current[rel]=sha(path.read_bytes())
 digest=sha('\n'.join(f'{path!r} {kind}' for path,kind in sorted(current.items())).encode())
 locks=dict(x.split() for x in (p/'tree.lock').read_text().splitlines() if x and not x.startswith('#'))
 assert digest==locks[label],(label,digest,locks[label])
 print('PASS exact donor full-tree hash (withheld member digests only)',label,digest)
 return digest
copy(copies_common,base_dir);apply(common,base_dir)
assert (base_dir/'src/citra_libretro/peel_api.h').read_bytes()==(root/'include/peel_api.h').read_bytes()
dig={'common':proof(base_dir,'common')}
gdir=work/'opengl';vdir=work/'vulkan';shutil.copytree(base_dir,gdir);shutil.copytree(base_dir,vdir)
apply([dynamic],gdir,False);copy(copies_dynamic,gdir);apply(gl,gdir)
dig['opengl']=proof(gdir,'opengl')
apply([vk[0],dynamic],vdir,False);copy(copies_dynamic,vdir);apply([vk[2]],vdir,False);copy(copies_vk,vdir)
dig['vulkan']=proof(vdir,'vulkan')
receipt={'mode':'exact-donor-tree-proof-using-hash-only-withheld-members-not-compile',
         'targets':sorted(targets),'base_core_entries':len(rows),'proven':dig}
(work/'receipt.json').write_text(json.dumps(receipt,indent=2)+'\n')
