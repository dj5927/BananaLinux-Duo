#!/usr/bin/env python3
"""Install only reviewed source-built engine ELF/notice data into a nonbootable development root."""
import hashlib, json, mmap, os, pathlib, re, shutil, stat, struct, sys, tempfile
P=pathlib.Path
PREFIX='usr/lib/banana/gpu-sa-development'
MARK='etc/banana/duolite-gpu-sa-dev-inert'
MARK_BYTES=b'duolite-gpu-sa-development-no-runtime-v1\n'
ENGINES={
 'ppsspp-sa202':('PPSSPPSDL',b'PPSSPP Duo GPU development candidate; runtime not admitted.'),
 'armsx2':('armsx2-sdl',b'ARMSX2 source/link qualification only; runtime is not admitted.'),
}
def need(ok,msg):
    if not ok: raise ValueError(msg)
def root(path):
    p=P(path); need(p.is_absolute() and p.is_dir() and p.resolve(strict=True)==p,'noncanonical root')
    return p
def regular(p,base):
    need(p.is_file() and not p.is_symlink() and p.resolve(strict=True)==p and p.is_relative_to(base),'unsafe regular input '+str(p))
    return p
def relpath(x):
    q=pathlib.PurePosixPath(x)
    need(not q.is_absolute() and q.as_posix()==x and all(c not in ('','.','..') for c in q.parts) and '\\' not in x,'unsafe relative path '+x)
    return q
def mkdir(base,rel):
    p=base
    for n in relpath(rel).parts:
        p=p/n
        if not p.exists():p.mkdir()
        need(p.is_dir() and not p.is_symlink() and p.resolve(strict=True)==p,'unsafe target directory '+str(p))
    return p
def sha(p):
    with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def put(src,base,rel,mode):
    q=relpath(rel);parent=mkdir(base,q.parent.as_posix());dst=parent/q.name
    if os.path.lexists(dst):
        regular(dst,base);need(sha(src)==sha(dst),'existing target bytes differ '+rel)
        dst.chmod(mode);return dst
    with tempfile.NamedTemporaryFile(prefix='.gpu-sa-install-',dir=parent,delete=False) as tmp:
        name=P(tmp.name)
    try:
        shutil.copyfile(src,name);name.chmod(mode)
        need(sha(src)==sha(name),'target copy differs '+rel)
        os.link(name,dst)
    finally:name.unlink(missing_ok=True)
    return dst
def mark(base):
    parent=mkdir(base,'etc/banana');p=parent/P(MARK).name
    if os.path.lexists(p):
        regular(p,base);need(p.read_bytes()==MARK_BYTES,'existing development marker differs')
    else:
        with p.open('xb') as f:f.write(MARK_BYTES)
        p.chmod(0o644)
def elf(p,kind):
    with p.open('rb') as f:b=f.read(64)
    need(len(b)>=64 and b[:6]==b'\x7fELF\x02\x01' and struct.unpack_from('<H',b,18)[0]==183,'not AArch64 ELF '+str(p))
    need(struct.unpack_from('<H',b,16)[0] in kind,'unexpected ELF type '+str(p))
def engine(name,build,target,notices):
    need(name in ENGINES and notices,'unreviewed engine install')
    build=root(build);target=root(target);exe,guard=ENGINES[name]
    found=[]
    for p in (build/'buildroot-build').rglob(exe):
        if p.is_file() and not p.is_symlink():
            regular(p,build)
            with p.open('rb') as f:
                if f.read(4)==b'\x7fELF':found.append(p)
    need(len(found)==1,'missing/ambiguous actual compiled engine '+name)
    p=found[0];elf(p,(2,3))
    with p.open('rb') as f,mmap.mmap(f.fileno(),0,access=mmap.ACCESS_READ) as m:
        need(m.find(guard)>=0,'runtime-denial guard missing '+name)
    put(p,target,f'{PREFIX}/{name}/{exe}',0o644)
    need(len(set(notices))==len(notices),'duplicate notice')
    for n in notices:
        src=regular(build/relpath(n),build)
        put(src,target,f'usr/share/licenses/duolite-gpu-sa/{name}/{n}',0o644)
    mark(target)
    print('GPU_SA_DEVELOPMENT_INSTALL',name,sha(p),'mode=0644 runtime=denied')
def staged_path(stage,rel,aliases=None):
    pending=list(relpath(rel).parts);parts=[];hops=0
    while pending:
        n=pending.pop(0)
        if n in ('','.'):continue
        if n=='..':
            need(parts,'staged symlink escape');parts.pop();continue
        p=stage.joinpath(*parts,n);mode=p.lstat().st_mode
        if stat.S_ISLNK(mode):
            hops+=1;need(hops<=32,'staged symlink cycle')
            v=os.readlink(p);need(v and not re.search(r'[\\\x00-\x1f\x7f]',v) and '//' not in v,'unsafe staged symlink')
            if aliases is not None:aliases.append((p.relative_to(stage).as_posix(),v))
            link=pathlib.PurePosixPath(v)
            if link.is_absolute():parts=[];pending=list(link.parts[1:])+pending
            else:pending=list(link.parts)+pending
        else:
            need(not pending or stat.S_ISDIR(mode),'non-directory staged component');parts.append(n)
    return regular(stage.joinpath(*parts),stage)
def shared(name,stage,build,target):
    need(name in ('libSDL3.so.0','libSDL3_ttf.so.0'),'unreviewed shared library')
    stage=root(stage);build=root(build);target=root(target)
    src=staged_path(stage,'usr/lib/'+name);elf(src,(3,))
    need(src.name==name or re.fullmatch(re.escape(name)+r'(?:\.[0-9]+)+',src.name),'unexpected staged library basename')
    put(src,target,'usr/lib/'+src.name,0o755)
    if src.name!=name:
        dst=target/'usr/lib'/name
        if os.path.lexists(dst):need(dst.is_symlink() and os.readlink(dst)==src.name,'unexpected target SONAME alias')
        else:dst.symlink_to(src.name)
    license=regular(build/'LICENSE.txt',build)
    put(license,target,'usr/share/licenses/duolite-gpu-sa/'+name+'/LICENSE.txt',0o644)
    print('GPU_SA_DEVELOPMENT_SDL',name,sha(src),'target SONAME alias only')
def extra_notices(name,build,target,manifest):
    need(name=='ppsspp-sa202','unreviewed extra notice target')
    build=root(build);target=root(target)
    selected=json.loads(P(manifest).read_text())
    need(isinstance(selected,dict) and len(selected)==41,'unexpected PPSSPP checked notice set')
    for n,row in selected.items():
        need(n.startswith('ext/') and '/src/tools/' not in n and not n.endswith('.license'),'unexpected PPSSPP notice path')
        src=regular(build/relpath(n),build)
        need(src.stat().st_size==row['bytes'] and sha(src)==row['sha256'],'PPSSPP checked notice differs '+n)
        put(src,target,f'usr/share/licenses/duolite-gpu-sa/{name}/{n}',0o644)
def shader_notices(build,target,names):
    build=root(build);target=root(target)
    expected={'LICENSE','third_party/glslang/LICENSE.txt','third_party/spirv-headers/LICENSE','third_party/spirv-tools/LICENSE'}
    need(len(names)==4 and set(names)==expected,'unexpected static shaderc notice paths')
    for n in names:
        put(regular(build/relpath(n),build),target,'usr/share/licenses/duolite-gpu-sa/armsx2-shaderc/'+n,0o644)

if __name__=='__main__':
    try:
        if len(sys.argv)>=6 and sys.argv[1]=='engine':engine(sys.argv[2],sys.argv[3],sys.argv[4],sys.argv[5:])
        elif len(sys.argv)==6 and sys.argv[1]=='shared':shared(*sys.argv[2:])
        elif len(sys.argv)==6 and sys.argv[1]=='extra-notices':extra_notices(*sys.argv[2:])
        elif len(sys.argv)==8 and sys.argv[1]=='shader-notices':shader_notices(sys.argv[2],sys.argv[3],sys.argv[4:])
        else:raise ValueError('invalid isolated development installer arguments')
    except (OSError,ValueError) as e:raise SystemExit(str(e))
