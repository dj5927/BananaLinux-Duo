#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-or-later
"""Rebuild exact 929 positive text source archive from existing verified local source only."""
import hashlib,io,json,os,re,sys,tarfile
from pathlib import Path,PurePosixPath
PIN="4b7b7721ad9de6039281390762372f364a1f30a6"
NAME="pirry-"+PIN+"-selected-source.tar"
SHA="bc20a68101afe4f4aae1fbbcf25d89cd13383c9900edec00837b92e43d89642b"
LOCK_SHA="86cf70de300a452c2758ed2eb5fe5ce343bfbc6db49c28fede5832867487b143"
def locked_source(source):
    source=Path(source).absolute();assert source.resolve(strict=True)==source and source.is_dir()
    lock=Path(__file__).resolve().parent/"pirry-source-lock.json"
    assert hashlib.sha256(lock.read_bytes()).hexdigest()==LOCK_SHA
    rows=json.loads(lock.read_text())
    assert len(rows)==929
    actual=set()
    for p in source.rglob("*"):
        assert not p.is_symlink()
        if p.is_file():actual.add(p.relative_to(source).as_posix())
        else:assert p.is_dir()
    assert actual==set(rows)
    return source,rows
def payload(source,rows,stream):
    count=0
    with tarfile.open(fileobj=stream,mode="w|",format=tarfile.USTAR_FORMAT) as t:
        for n,h in sorted(rows.items()):
            q=PurePosixPath(n)
            assert not q.is_absolute() and ".." not in q.parts and q.suffix.lower() not in (".wav",".flac",".mp3",".ogg",".rom",".bin",".png",".ttf",".otf",".so",".dll",".a",".lib")
            p=source/n;assert p.resolve(strict=True)==p and p.is_file() and not p.is_symlink()
            b=p.read_bytes();assert hashlib.sha256(b).hexdigest()==h and b"\0" not in b
            i=tarfile.TarInfo("yabasanshiro-pirry-"+PIN+"/"+n);i.size=len(b);i.mode=0o644;i.mtime=i.uid=i.gid=0;i.uname=i.gname=""
            t.addfile(i,io.BytesIO(b));count+=len(b)
    assert count==19442770
def rebuild(source,cache):
    source,rows=locked_source(source)
    cache=Path(cache).absolute();assert cache.resolve(strict=True)==cache and cache.is_dir()
    assert not any(cache.iterdir()),"cache must be distinct and empty"
    out=cache/NAME;tmp=cache/("."+NAME+".part")
    with os.fdopen(os.open(tmp,os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW,0o600),"wb") as f:
        payload(source,rows,f);f.flush();os.fsync(f.fileno())
    assert tmp.stat().st_size==20162560 and hashlib.file_digest(tmp.open("rb"),"sha256").hexdigest()==SHA
    os.link(tmp,out,follow_symlinks=False);tmp.unlink()
    print("PASS exact deterministic 929 verified text-only Pirry source files",SHA)
if __name__=="__main__":
    assert len(sys.argv)==3
    rebuild(*sys.argv[1:])
