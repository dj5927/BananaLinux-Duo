#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-or-later
"""Owner-local isolated EasyCast storage, no game or firmware acquisition."""
import ctypes, errno, hashlib, os, pathlib, secrets, stat, sys
def directory(p):
    if p.is_symlink(): raise ValueError("profile symlink")
    p.mkdir(parents=True,exist_ok=True)
    if not stat.S_ISDIR(p.lstat().st_mode) or p.resolve(strict=True)!=p.absolute():
        raise ValueError("profile directory or symlink ancestor")
    return p
def file_ok(p,n):
    try:
        st=p.lstat()
        return stat.S_ISREG(st.st_mode) and st.st_size==n
    except OSError:return False
def seed(src,dst,n):
    if dst.exists() or dst.is_symlink():
        if not file_ok(dst,n):raise ValueError("invalid retained private BIOS/flash")
        return
    fd=os.open(src,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK|os.O_CLOEXEC)
    dirfd=-1;tmp=None
    try:
        st=os.fstat(fd)
        if not stat.S_ISREG(st.st_mode) or st.st_size!=n:raise ValueError("invalid user BIOS/flash")
        with os.fdopen(fd,'rb') as f:
            fd=-1
            data=f.read(n+1)
        if len(data)!=n:raise ValueError("changed user BIOS/flash")
        # Pin the private directory and publish atomically without replacing any
        # existing file. Linux exFAT and FAT implement RENAME_NOREPLACE too;
        # hardlinks are not required. Unsupported filesystems fail closed.
        dirfd=os.open(dst.parent,os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW|os.O_CLOEXEC)
        name='.seed-'+secrets.token_hex(16)
        tfd=os.open(name,os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW|os.O_CLOEXEC,0o600,dir_fd=dirfd)
        tmp=name
        with os.fdopen(tfd,'wb') as f:
            f.write(data);f.flush();os.fsync(f.fileno())
        rename=ctypes.CDLL(None,use_errno=True).renameat2
        rename.argtypes=(ctypes.c_int,ctypes.c_char_p,ctypes.c_int,ctypes.c_char_p,ctypes.c_uint)
        rename.restype=ctypes.c_int
        if rename(dirfd,os.fsencode(tmp),dirfd,os.fsencode(dst.name),1)!=0:
            error=ctypes.get_errno()
            if error==errno.EEXIST:
                raise ValueError("private profile created concurrently; retained without overwrite")
            raise OSError(error,os.strerror(error))
        tmp=None
    finally:
        if fd>=0:os.close(fd)
        if tmp and dirfd>=0:os.unlink(tmp,dir_fd=dirfd)
        if dirfd>=0:os.close(dirfd)
def prepare(rom,root=pathlib.Path('/data'),sd=pathlib.Path('/run/sd2')):
    rom=pathlib.Path(rom)
    if rom.is_symlink() or not rom.is_file():raise ValueError("regular disc required")
    rom=rom.resolve(strict=True)
    roots=[p for p in (root/'roms/dreamcast',sd/'roms/dreamcast') if p.resolve()==p.absolute()]
    if not any(rom.is_relative_to(x) for x in roots) or rom.suffix.lower() not in ('.cdi','.gdi','.chd','.cue'):
        raise ValueError("Dreamcast disc required")
    if any(ord(c)<32 for c in str(rom)):raise ValueError("disc path")
    # No symlink traversal inside the writable private owner directory.
    base=directory(directory(root/'banana')/'owner-flycast-sa-test')
    key=hashlib.sha256(os.fsencode(rom)).hexdigest()
    work=directory(base/key)
    config=directory(directory(work/'config')/'flycast')
    dat=directory(directory(work/'data')/'flycast')
    # Seed only private copies, precisely sized, from user-provided firmware.
    if not (file_ok(dat/'dc_boot.bin',2097152) and file_ok(dat/'dc_nvmem.bin',131072)):
        choices=[]
        for prefix in (root,sd):
            for bios in (prefix/'bios/dc',prefix/'bios/dreamcast',prefix/'bios'):
                if bios.is_symlink() or bios.resolve()!=bios.absolute():continue
                b=bios/'dc_boot.bin';f=bios/'dc_flash.bin'
                if not file_ok(f,131072):f=bios/'dc_nvmem.bin'
                if file_ok(b,2097152) and file_ok(f,131072):choices.append((b,f))
        if not choices:raise ValueError("your dc_boot.bin and dc_flash.bin are required")
        b,f=choices[0];seed(b,dat/'dc_boot.bin',2097152);seed(f,dat/'dc_nvmem.bin',131072)
    return work
if __name__=='__main__':
    try:
        if len(sys.argv)!=2:raise ValueError("disc argument")
        print(prepare(sys.argv[1]))
    except (OSError,ValueError) as e:
        print("EasyCast owner:",e,file=sys.stderr);sys.exit(69)
