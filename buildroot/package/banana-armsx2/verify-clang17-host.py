#!/usr/bin/env python3
"""Exact Ubuntu host compiler and ARM64 ABI witness; never runs target code."""
import hashlib,json,os,re,shlex,subprocess,sys
from pathlib import Path
HERE=Path(__file__).resolve().parent
LOCK=json.loads((HERE/'llvm17-host-lock.json').read_text())
TRIPLE='aarch64-buildroot-linux-gnu'
SCOPE='isolated ARM64 compiler ABI/link witness; no target execution or installation'
VERSION='1:17.0.6-9ubuntu1'
ALIASES={'clang-17':'usr/lib/llvm-17/bin/clang','clang++-17':'usr/lib/llvm-17/bin/clang','ld.lld-17':'usr/lib/llvm-17/bin/lld','llvm-ar-17':'usr/lib/llvm-17/bin/llvm-ar','llvm-ranlib-17':'usr/lib/llvm-17/bin/llvm-ar','llvm-nm-17':'usr/lib/llvm-17/bin/llvm-nm'}

def need(ok,msg):
    if not ok:raise ValueError(msg)
def digest(p):
    with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def regular(p,root):
    q=p.resolve(strict=True);need(q.is_file() and q.is_relative_to(root),'unsafe host/SDK file '+str(p));return q
def run(*a,stderr=False):
    return subprocess.check_output(list(map(str,a)),text=True,stderr=subprocess.STDOUT if stderr else None)
def verify_debs(directory):
    d=directory.resolve(strict=True);need(d==directory and d.is_dir(),'noncanonical host deb directory')
    files={Path(v['filename']).name:v for v in LOCK['packages'].values()};need({p.name for p in d.iterdir()}==set(files),'unexpected host LLVM deb set')
    for n,v in sorted(files.items()):
        p=d/n;need(p.is_file() and not p.is_symlink() and p.stat().st_size==v['bytes'] and digest(p)==v['sha256'],'changed exact Ubuntu host LLVM deb '+n)
    print('ARMSX2_HOST_CLANG_DEBS '+json.dumps({'packages':sorted(LOCK['packages']),'lock_sha256':digest(HERE/'llvm17-host-lock.json'),'scope':LOCK['scope']},sort_keys=True),flush=True)
def verify_host_files(root):
    for n,h in LOCK['host_files_sha256'].items():
        p=regular(root/n,root);need(digest(p)==h,'changed official LLVM host file '+n)
    for n,target in ALIASES.items():
        p=root/'usr/bin'/n;need(regular(p,root)==root/target and os.access(p,os.X_OK),'unexpected exact compiler alias '+n)
    for n in LOCK['packages']:
        p=regular(root/'usr/share/doc'/n/'copyright',root);need(digest(p)==LOCK['notice_sha256'],'changed LLVM host license notice '+n)
    need(digest(HERE/'llvm17-host-copyright.txt')==LOCK['notice_sha256'],'changed reviewed LLVM copyright')
def verify_installed():
    need(LOCK['version']==VERSION,'unexpected LLVM identity')
    actual={}
    for n in LOCK['packages']:
        fields=run('/usr/bin/dpkg-query','-W','-f=${Package}\t${Version}\t${Architecture}\n',n).strip().split('\t')
        need(fields==[n,VERSION,'amd64'],'wrong installed exact LLVM package '+n);actual[n]=fields[1]
    verify_host_files(Path('/'))
    for name,expected in [('clang-17','Ubuntu clang version 17.0.6 (9ubuntu1)'),('ld.lld-17','Ubuntu LLD 17.0.6')]:
        need(run('/usr/bin/'+name,'--version').startswith(expected),'unexpected official host compiler version')
    print('ARMSX2_HOST_CLANG_INSTALLED '+json.dumps({'packages':actual,'notice_sha256':LOCK['notice_sha256'],'host_files_sha256':LOCK['host_files_sha256'],'scope':LOCK['scope']},sort_keys=True),flush=True)
def check_sdk(host,stage,triple,cross):
    need(host.is_absolute() and host.resolve(strict=True)==host and host.is_dir(),'noncanonical Buildroot host')
    need(triple==TRIPLE and stage==host/TRIPLE/'sysroot' and stage.resolve(strict=True)==stage and stage.is_dir(),'wrong Buildroot target sysroot')
    need(cross==str(host/'bin/aarch64-linux-'),'wrong Buildroot target cross prefix')
    ext=host/'opt/ext-toolchain';need(ext.resolve(strict=True)==ext and ext.is_dir(),'wrong exact external GCC root')
    gcc=regular(Path(cross+'g++'),host);need(os.access(gcc,os.X_OK),'missing target cross wrapper')
    cmd=Path(cross+'g++')
    need(run(cmd,'-dumpmachine').strip()==TRIPLE and run(cmd,'-dumpfullversion').strip()=='14.3.0','wrong exact GCC target ABI')
    need(Path(run(cmd,'-print-sysroot').strip()).resolve(strict=True)==stage,'GCC wrapper does not use exact staging sysroot')
    for opt in ('-print-libgcc-file-name','-print-file-name=crtbeginS.o','-print-file-name=libstdc++.so'):
        q=regular(Path(run(cmd,opt).strip()),host);need(q.is_relative_to(ext) or q.is_relative_to(stage),'GCC target support file outside reviewed roots')
    return ext

def wrappers(directory,host,stage,ext,clang_root=Path('/')):
    directory.mkdir(mode=0o700)
    for n,compiler in [('cc','clang-17'),('cxx','clang++-17')]:
        argv=[str(clang_root/'usr/bin'/compiler),'--target='+TRIPLE,'--sysroot='+str(stage),'--gcc-toolchain='+str(ext)]
        if n=='cxx':argv+=['-stdlib=libstdc++']
        # Fixed cross flags last: an accidental duplicate cannot select a host ABI.
        body='#!/bin/sh\nexec '+shlex.quote(argv[0])+' "$@" '+shlex.join(argv[1:])+'\n'
        p=directory/n;p.write_text(body);p.chmod(0o700)

def abi_fixture(directory,host,stage,ext,objdump,clang_root=Path('/')):
    cxx=directory/'cxx'; source=HERE/'verify-preserve-most.cpp'; obj=directory/'preserve-most.o';elf=directory/'preserve-most'
    flags=['-march=armv8-a','-moutline-atomics','-Werror=unknown-attributes','-O2']
    link=['--ld-path='+str(clang_root/'usr/bin/ld.lld-17'),'--rtlib=libgcc','--unwindlib=libgcc','-Wl,-z,max-page-size=65536']
    trace=run(cxx,*flags,*link,'-###',source,'-o',elf,stderr=True); (directory/'driver.log').write_text(trace)
    commands=[shlex.split(l.strip()) for l in trace.splitlines() if l.lstrip().startswith('"')]
    need(len(commands)==2,'unexpected Clang compile/link driver shape')
    cc,ld=commands
    need('-cc1' in cc and cc[cc.index('-triple')+1]==TRIPLE and cc[cc.index('-isysroot')+1]==str(stage),'wrong Clang target or sysroot')
    allowed=(stage,ext,clang_root/'usr/lib/llvm-17/lib/clang/17')
    for i,arg in enumerate(cc[:-1]):
        if arg in ('-internal-isystem','-internal-externc-isystem','-isystem','-resource-dir'):
            q=Path(os.path.normpath(cc[i+1]));need(q.is_absolute() and any(q.is_relative_to(x) for x in allowed),'Clang fallback header path '+str(q))
    need(Path(ld[0]).resolve(strict=True)==(clang_root/'usr/lib/llvm-17/bin/lld').resolve(strict=True) and '--sysroot='+str(stage) in ld,'wrong Clang linker or sysroot')
    need(ld[ld.index('-dynamic-linker')+1]=='/lib/ld-linux-aarch64.so.1' and all(x in ld for x in ('-lstdc++','-lgcc_s','-lgcc','-lc')),'wrong GNU target C++/loader ABI')
    for a in ld:
        if a.startswith('-L'):
            q=Path(os.path.normpath(a[2:]));need(any(q.is_relative_to(x) for x in (stage,ext)),'host library search path '+str(q))
        if a.endswith('.o') and Path(a).name.startswith(('crt','Scrt')):
            q=Path(a).resolve(strict=True);need(any(q.is_relative_to(x) for x in (stage,ext)),'host startup object '+str(q))
    subprocess.run([str(cxx),*flags,'-c',str(source),'-o',str(obj)],check=True)
    subprocess.run([str(cxx),*link,str(obj),'-o',str(elf)],check=True)
    headers=run('/usr/bin/readelf','-W','-h','-d','-l',elf)
    deps=set(re.findall(r'\(NEEDED\).*?\[([^\]]+)\]',headers))
    need(re.search(r'Class:\s+ELF64',headers) and re.search(r'Machine:\s+AArch64',headers) and 'Requesting program interpreter: /lib/ld-linux-aarch64.so.1' in headers and not re.search(r'\((?:RPATH|RUNPATH)\)',headers),'wrong ARM64 fixture ELF')
    need(deps=={'libstdc++.so.6','libgcc_s.so.1','libm.so.6','libc.so.6'},'wrong exact GNU ABI fixture dependencies')
    dis=run(objdump,'-d',obj);m=re.search(r'<preserve_most_witness>:\n(.*?)(?:\n\n|\Z)',dis,re.S);need(m,'missing preserve_most witness symbol')
    saves='\n'.join(l for l in m[1].splitlines() if re.search(r'\b(?:stp|str)\s+x',l));restores='\n'.join(l for l in m[1].splitlines() if re.search(r'\b(?:ldp|ldr)\s+x',l))
    for i in range(9,16):need(re.search(r'\bx'+str(i)+r'\b',saves) and re.search(r'\bx'+str(i)+r'\b',restores),'missing JIT preserve_most saved/restored register x'+str(i))
    (directory/'preserve-most.asm').write_text(m[0]+'\n')
    receipt={'scope':SCOPE,'target':TRIPLE,'host_version':VERSION,'preserved_registers':list(range(9,16)),'elf_sha256':digest(elf),'object_sha256':digest(obj),'driver_sha256':digest(directory/'driver.log'),'disassembly_sha256':digest(directory/'preserve-most.asm'),'wrapper_sha256':{n:digest(directory/n) for n in ('cc','cxx')},'host_lock_sha256':digest(HERE/'llvm17-host-lock.json'),'needed':sorted(deps)}
    (directory/'receipt.json').write_text(json.dumps(receipt,sort_keys=True)+'\n');print('ARMSX2_CLANG17_ABI '+json.dumps(receipt,sort_keys=True),flush=True)

def main():
    need(len(sys.argv)>1,'missing LLVM verification phase');phase=sys.argv[1]
    if phase=='debs' and len(sys.argv)==3:verify_debs(Path(sys.argv[2]))
    elif phase=='installed' and len(sys.argv)==2:verify_installed()
    elif phase=='prepare' and len(sys.argv)==7:
        host,stage,triple,cross,build=Path(sys.argv[2]),Path(sys.argv[3]),sys.argv[4],sys.argv[5],Path(sys.argv[6]);verify_installed();ext=check_sdk(host,stage,triple,cross)
        need(build.resolve(strict=True)==build and build.is_dir(),'unexpected package build directory')
        d=build/'banana-clang17';wrappers(d,host,stage,ext);abi_fixture(d,host,stage,ext,regular(Path(cross+'objdump'),host))
    else:raise ValueError('invalid exact LLVM host phase')
if __name__=='__main__':
    try:main()
    except (OSError,ValueError,KeyError,IndexError,subprocess.CalledProcessError) as e:sys.exit('REFUSED ARMSX2 CLANG17: '+str(e))
