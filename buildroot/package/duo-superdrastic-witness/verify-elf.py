#!/usr/bin/env python3
"""Static ELF provenance witness only. Never preload or execute the library."""
import json, os, pathlib, re, stat, struct, subprocess, sys, hashlib
if not __debug__: raise SystemExit("verification requires assertions enabled")
assert len(sys.argv)==4, 'exact Buildroot SDK required'
p=pathlib.Path(sys.argv[1]); tool=sys.argv[2]; stage=pathlib.Path(sys.argv[3]); b=p.read_bytes()
assert b[:6]==b'\x7fELF\x02\x01' and struct.unpack_from('<HH',b,16)==(3,183), 'not AArch64 ELF shared object'
def show(*args, path=p): return subprocess.check_output([tool,*args,str(path)],text=True)
d=show('-W','-d')
needed=set(re.findall(r'\(NEEDED\).*?\[(.*?)\]',d))

s=show('-W','--dyn-syms'); names=('SDL_PollEvent','SDL_PauseAudio','SDL_OpenAudio','SDL_LockTexture','SDL_UnlockTexture','SDL_UpdateTexture','SDL_RenderCopy','SDL_RenderPresent')
exports=[]
for name in names:
    matches=[line for line in s.splitlines() if re.search(r'\b'+name+r'(?:@@?\S+)?$',line)]
    if matches and any(' UND ' not in line for line in matches): exports.append(name)
# Record actual linked object before later admission/provider checks, including
# exact defined exports, so a false-negative guard cannot hide link evidence.
headers=show('-W','-l')
print('SUPERDRASTIC_LINK_RECEIPT '+json.dumps({
    'sha256':hashlib.sha256(b).hexdigest(),'bytes':len(b),'machine':'AArch64',
    'elf_type':'DYN','needed':sorted(needed),'defined_exports':exports,
    'rpath_present':'(RPATH)' in d or '(RUNPATH)' in d,
    'interp_present':'INTERP' in headers or 'Requesting program interpreter:' in headers,
    'scope':'static compile/link only; no constructor or runtime execution'
},sort_keys=True),flush=True)
assert '(RPATH)' not in d and '(RUNPATH)' not in d
assert 'INTERP' not in headers and 'Requesting program interpreter:' not in headers
assert exports==list(names),exports
loader='ld-linux-aarch64.so.1'
assert 'libdrm.so.2' in needed and needed <= {'libdrm.so.2','libc.so.6','libm.so.6','libgcc_s.so.1','libpthread.so.0','libdl.so.2',loader},needed
if loader in needed:
    # DT_NEEDED on the glibc loader is not a PT_INTERP program header.
    # Resolve only its canonical target-root path, including target-root
    # absolute symlinks. Never follow a link to the host /lib.
    assert stage.is_absolute() and stage.resolve(strict=True)==stage and stage.is_dir()
    pending=['lib',loader]; parts=[]; hops=0
    while pending:
        n=pending.pop(0)
        if n in ('','.'): continue
        if n=='..':
            assert parts,'SDK loader path escapes target root'
            parts.pop(); continue
        q=stage.joinpath(*parts,n); mode=q.lstat().st_mode
        if stat.S_ISLNK(mode):
            hops+=1; assert hops<=32,'SDK loader symlink loop'
            dest=os.readlink(q)
            assert dest and not re.search(r'[\\\x00-\x1f\x7f]',dest) and '//' not in dest
            link=pathlib.PurePosixPath(dest)
            if link.is_absolute(): parts=[]; pending=list(link.parts[1:])+pending
            else: pending=list(link.parts)+pending
        else:
            assert not pending or stat.S_ISDIR(mode),'SDK loader path not directory'
            parts.append(n)
    q=stage.joinpath(*parts)
    assert q.resolve(strict=True)==q and q.is_relative_to(stage) and q.is_file()
    data=q.read_bytes()
    assert data[:6]==b'\x7fELF\x02\x01' and struct.unpack_from('<HH',data,16)==(3,183),'wrong SDK loader ABI'
    ld=show('-W','-d',path=q)
    assert re.findall(r'\(SONAME\).*?\[(.*?)\]',ld)==[loader],'wrong SDK loader SONAME'
    assert '(RPATH)' not in ld and '(RUNPATH)' not in ld,'unexpected SDK loader RPATH'
    print('SUPERDRASTIC_SDK_LOADER '+json.dumps({'soname':loader,'stage_relative':q.relative_to(stage).as_posix(),
        'bytes':len(data),'sha256':hashlib.sha256(data).hexdigest(),'scope':'exact staged glibc ABI provider only'},sort_keys=True),flush=True)
print('Static AArch64 companion ABI witness:',hashlib.sha256(b).hexdigest(),sorted(needed),len(names),'symbols; no runtime execution')
