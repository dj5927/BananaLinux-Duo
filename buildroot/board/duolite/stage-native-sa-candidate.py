#!/usr/bin/env python3
"""Install only non-launchable candidate ELF and exact pinned source notices.

No launch, owner marker, config, assets, ROM/BIOS, state, user save or
staging filesystem writes. A separate actual sealed-root receipt is needed.
"""
import hashlib,json,os,re,stat,struct,subprocess,sys
from pathlib import Path
PINS={'gbads':('banana-gbads','2b7130a3b9499c699ca67a2714766ed409339a89','gba-ds',13),
      'gbads-mgba':('banana-gbads-mgba','143adf5aa2a60c6036810b0cd72445e13d74b0e6',None,3),
      'duckstation-legacy':('banana-duckstation-legacy','bfa792ddbff11c102521124f235ccb310cac6e6a','duckstation-nogui',40)}
def need(ok,msg):
    if not ok:raise ValueError(msg)
def safe_rel(rel):
    return bool(re.fullmatch(r'[A-Za-z0-9_+./-]+',rel)) and all(p not in ('','.','..') for p in rel.split('/'))
def real_dir(p):
    p=Path(p)
    need(p.is_absolute() and p.resolve(strict=True)==p and p.is_dir(),'unsafe root '+str(p))
    return p
def regular(root,rel):
    need(safe_rel(rel),'unsafe source member '+rel)
    p=root/rel
    need(p.resolve(strict=True)==p and p.is_file() and not p.is_symlink(),'invalid source file '+rel)
    return p
def sha(p):
    h=hashlib.sha256()
    with p.open('rb') as f:
        while b:=f.read(1024*1024):h.update(b)
    return h.hexdigest()
def notice_map(pkg,packages):
    name,pin,_,count=PINS[pkg]
    d=real_dir(packages/name); file=regular(d,name+'.hash')
    rows={}
    for line in file.read_text().splitlines():
        if not line.strip() or line.lstrip().startswith('#'):continue
        m=re.fullmatch(r'sha256\s+([a-f0-9]{64})\s+(\S+)',line)
        need(m is not None,'invalid pinned hash row')
        h,rel=m.groups();need(safe_rel(rel) and rel not in rows,'duplicate/unsafe pinned hash path')
        rows[rel]=h
    archive=f'{name}-{pin}.tar.gz';need(archive in rows,'missing pinned source archive')
    rows.pop(archive)
    need(len(rows)==count and 'LICENSE' in rows,'wrong exact notice count '+pkg)
    return rows
def safe_dir(root,rel):
    need(safe_rel(rel),'unsafe install directory')
    p=root
    for part in rel.split('/'):
        p=p/part
        if not os.path.lexists(p):p.mkdir(mode=0o755)
        need(p.is_dir() and not p.is_symlink() and p.resolve(strict=True)==p,'unsafe target directory '+str(p))
    return p
def write(root,rel,src):
    need(safe_rel(rel),'unsafe install path')
    head,name=rel.rsplit('/',1);d=safe_dir(root,head);dst=d/name
    # Buildroot can retry install-target after a failed interruption. Permit
    # only exactly identical old file bytes; no overwrite, symlink or chmod.
    if os.path.lexists(dst):
        need(dst.is_file() and not dst.is_symlink() and stat.S_IMODE(dst.stat().st_mode)==0o644 and sha(dst)==sha(src),'unexpected candidate destination '+rel)
    else:
        with src.open('rb') as f,dst.open('xb') as o:
            while b:=f.read(1024*1024):o.write(b)
        dst.chmod(0o644)
    return sha(dst)
def elf_header(p):
    with p.open('rb') as f:h=f.read(64)
    need(len(h)==64 and h[:6]==b'\x7fELF\x02\x01','not little-endian ELF64')
    kind,machine=struct.unpack_from('<HH',h,16)
    need(kind in (2,3) and machine==183,'not AArch64 executable')
    r=subprocess.run(['/usr/bin/readelf','-W','-h','-l','-d',str(p)],capture_output=True,text=True,timeout=30,check=True)
    need(not r.stderr and re.search(r'Machine:\s+AArch64',r.stdout),'invalid AArch64 loader metadata')
    need(re.findall(r'Requesting program interpreter:\s*([^\]]+)\]',r.stdout)==['/lib/ld-linux-aarch64.so.1'],'unexpected target program interpreter')
    need(not re.search(r'\((?:RPATH|RUNPATH)\)',r.stdout),'unexpected target ELF RPATH')
    needed=sorted(set(re.findall(r'\(NEEDED\).*?\[([^\]]+)\]',r.stdout)))
    need(needed and all(re.fullmatch(r'[A-Za-z0-9_.+-]+',n) for n in needed),'unsafe target dependency')
    return needed
def stage(engine,target,binary,primary,mgba,packages):
    need(engine in ('gbads','duckstation-legacy'),'unknown candidate')
    target=real_dir(target);primary=real_dir(primary);packages=real_dir(packages)
    _,_,name,_=PINS[engine]
    expected={'gbads':'build/banana-lite/gba-ds','duckstation-legacy':'buildroot-build/bin/duckstation-nogui'}[engine]
    p=regular(primary,expected);need(p==Path(binary),'wrong exact build candidate path')
    needed=elf_header(p)
    srcs={engine:primary}
    if engine=='gbads':srcs['gbads-mgba']=real_dir(mgba)
    else:need(mgba=='-','unexpected second source root')
    # Check all original bytes before creating any destination.
    files={}
    for kind,source in srcs.items():
        for rel,h in notice_map(kind,packages).items():
            q=regular(source,rel);need(sha(q)==h,'changed source notice '+kind+'/'+rel)
            files[f'usr/share/licenses/duo-native-candidates/{kind}/{rel}']=q
    # These paths are explicitly separate from actual launcher paths, remain
    # non-executable, and no menu/ROM path references them.
    elfrel=f'usr/lib/banana/sa-candidates/{engine}/{name}'
    files[elfrel]=p
    hashes={rel:write(target,rel,q) for rel,q in sorted(files.items())}
    print('SA_PRIVATE_CANDIDATE '+json.dumps({'engine':engine,'elf':elfrel,'elf_sha256':hashes[elfrel],
      'bytes':p.stat().st_size,'needed':needed,'mode':'0644','notice_count':len(hashes)-1,
      'files':hashes,'runtime_supported':False,'redistribution_admitted':False},sort_keys=True,separators=(',',':')),flush=True)
if __name__=='__main__':
    try:
        need(len(sys.argv)==7,'expected engine target binary source mgba-source package-root')
        stage(*sys.argv[1:])
    except (OSError,ValueError,struct.error,subprocess.SubprocessError) as e:
        sys.exit('REFUSED: '+str(e))
