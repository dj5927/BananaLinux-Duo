#!/usr/bin/env python3
"""Verify native Lite GPT/A/B payloads, or recover the exact blank-B CI artifact offline."""
import argparse
import errno
import gzip
import hashlib
import json
import os
from pathlib import Path
import re
import stat
import struct
import subprocess
import tempfile
import uuid
import zlib

HERE = Path(__file__).resolve().parent
S = 512
PARTS = ((32768,524288,"boot","ebd0a0a2-b9e5-4433-87c0-68b6b72699c7",0x8000000000000004),
         (557056,2097152,"banana-root-a","0fc63daf-8483-4772-8e79-3d69d8477de4",0),
         (2654208,2097152,"banana-root-b","0fc63daf-8483-4772-8e79-3d69d8477de4",0))
# genimage rounds the final disk with its backup GPT to a 4 KiB block.
SIZE = ((PARTS[2][0]+PARTS[2][1]+33+7)//8*8)*S
CHUNK = 1024*1024
DZ = b"hsqs"
KERNEL = "Image"
DTB = "dtbs/qcom/sm6125-retroid-pocket-duo-lite.dtb"
BLS = "loader/entries/banana.conf"


def require(ok, detail):
    if not ok:
        raise ValueError(detail)


def local(path):
    p=Path(path).absolute()
    require(p.resolve(strict=True)==p and p.parts[1:2] not in (("dev",),("sys",),("proc",))
            and stat.S_ISREG(p.lstat().st_mode),"expected a canonical regular local file")
    fd=os.open(p,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK|os.O_CLOEXEC)
    if not stat.S_ISREG(os.fstat(fd).st_mode):
        os.close(fd)
        raise ValueError("not a regular local file")
    return os.fdopen(fd,"rb")


def pread(f,off,n):
    b=os.pread(f.fileno(),n,off)
    require(len(b)==n,"truncated image extent")
    return b


def hash_extent(f,off,n):
    h=hashlib.sha256()
    while n:
        k=min(n,CHUNK)
        h.update(pread(f,off,k))
        off+=k
        n-=k
    return h.hexdigest()


def zero_extent(f,off,end):
    while off<end:
        try:
            off=os.lseek(f.fileno(),off,os.SEEK_DATA)
        except OSError as e:
            if e.errno==errno.ENXIO:
                return True
            if e.errno!=errno.EINVAL:
                raise
        if off>=end:
            break
        b=pread(f,off,min(CHUNK,end-off))
        if b.count(0)!=len(b):
            return False
        off+=len(b)
    return True


def layout(f):
    require(os.fstat(f.fileno()).st_size==SIZE,"wrong whole image size")
    m=pread(f,0,S)
    require(m[510:512]==b"\x55\xaa" and m[450]==0xee and not any(m[462:510]),
            "not an exclusive protective GPT MBR")
    def head(pos):
        sector=pread(f,pos*S,S)
        h=struct.unpack_from("<8sIIIIQQQQ16sQIII",sector)
        magic,ver,size,crc,res,here,other,first,last,disk,at,n,width,arr_crc=h
        require((magic,ver,size,res,here,first,last,n,width)==
                (b"EFI PART",65536,92,0,pos,34,SIZE//S-34,128,128),"malformed Lite GPT header")
        require((other,at)==((SIZE//S-1,2) if pos==1 else (1,SIZE//S-33)),
                "wrong GPT mirror or partition array offset")
        patched=bytearray(sector[:92]); patched[16:20]=bytes(4)
        tab=pread(f,at*S,n*width)
        require(zlib.crc32(patched)==crc and zlib.crc32(tab)==arr_crc,"GPT checksum mismatch")
        return disk,tab
    disk,tab=head(1)
    require(head(SIZE//S-1)==(disk,tab) and not any(tab[384:]),
            "GPT mirror differs or unexpected extra partition exists")
    ids=[]
    for i,(start,n,name,typ,flags) in enumerate(PARTS):
        t,key,l,r,attr,label=struct.unpack_from("<16s16sQQQ72s",tab,i*128)
        require((l,r-l+1,label.decode("utf-16le").rstrip("\0"),str(uuid.UUID(bytes_le=t)),attr)==
                (start,n,name,typ,flags),"wrong Lite GPT partition identity or geometry")
        ids.append(uuid.UUID(bytes_le=key))
    require(all(x.int for x in ids) and len(set(ids))==3,"duplicate or null partition UUID")
    return ids


def root_used(f,start,slot="A"):
    data=pread(f,start,96)
    magic,inodes=struct.unpack_from("<4sI",data)
    size=struct.unpack_from("<I",data,12)[0]
    comp=struct.unpack_from("<H",data,20)[0]
    major,minor=struct.unpack_from("<HH",data,28)
    used=struct.unpack_from("<Q",data,40)[0]
    require(magic==DZ and inodes and 4096<=size<=1048576 and not size&(size-1)
            and (major,minor,comp)==(4,0,5) and 96<=used<=PARTS[1][1]*S,
            f"root {slot} is not a bounded SquashFS 4.0 LZ4 payload")
    return used


def check_pairs(raw,squash):
    with local(raw) as f, local(squash) as s:
        ids=layout(f)
        n=os.fstat(s.fileno()).st_size
        root=hash_extent(s,0,n)
        for slot,(start,count,*_) in zip(("A","B"),PARTS[1:]):
            off=start*S
            require(root_used(f,off,slot)<=n<=count*S
                    and hash_extent(f,off,n)==root,"missing or altered A/B SquashFS payload")
    return {"root_a":str(ids[1]),"root_b":str(ids[2]),"squashfs_bytes":n,"sha256":root}


def check_gzip(raw,packed):
    with local(raw) as source, local(packed) as compressed:
        with gzip.GzipFile(fileobj=compressed,mode="rb") as decoded:
            while b:=source.read(CHUNK):
                require(decoded.read(len(b))==b,"gzip replay differs from verified raw image")
            require(not decoded.read(1),"gzip has data beyond verified raw image")


def run(*args):
    p=subprocess.run([str(x) for x in args],stdout=subprocess.PIPE,stderr=subprocess.PIPE)
    require(p.returncode==0,f"{args[0]} failed: {p.stderr.decode(errors='replace').strip()}")
    return p.stdout


def verify_boot(raw,ids,work):
    run("python3",HERE/"verify-boot-fat.py",raw)
    view=f"{raw}@@{PARTS[0][0]*S}"
    found={line.removeprefix("::").strip("/") for line in run("mdir","-a","-b","-/","-i",view,"::").decode().splitlines()
           if line.startswith("::")}
    want={KERNEL,DTB,BLS,"dtbs","dtbs/qcom","loader","loader/entries"}
    require(found==want,"foreign/incomplete exact Lite FAT16 boot files")
    evidence={}
    for n,source in enumerate((KERNEL,DTB,BLS)):
        out=work/f"boot-{n}"
        run("mcopy","-i",view,"::/"+source,out)
        with local(out) as f:
            z=os.fstat(f.fileno()).st_size
            require(z>0,"empty FAT boot asset")
            evidence[source]={"bytes":z,"sha256":hash_extent(f,0,z)}
    b=(work/"boot-2").read_text()
    expected=(HERE/"banana.conf").read_text().replace("@DUO_ROOT_A@",str(ids[1]))
    require(b==expected,"BLS does not match exact Lite entry with GPT root-A PARTUUID and ro flags")
    return evidence


def read_root_markers(squash):
    values={}
    for name,want in (("board","duolite"),("update-family","duolite-rgds-v1")):
        val=run("unsquashfs","-cat",squash,f"etc/banana/{name}").decode().strip()
        require(val==want,"wrong root A board or update family")
        values[name]=val
    listing=run("unsquashfs","-ls",squash).decode().splitlines()
    require("squashfs-root/etc/banana/update-enabled" not in listing,"OTA activation marker present")
    probe="usr/libexec/banana/duolite-launch-hardware"
    files=run("unsquashfs","-ll",squash,probe).decode().splitlines()
    require(any(re.match(r"^-..x",x) and x.rstrip().endswith("squashfs-root/"+probe) for x in files),
            "missing executable: "+probe)
    return {**values,"ota_activation":False}


def extract_exact(source,sha,work):
    spool,raw=work/"verified.gz",work/"input.raw"
    actual=hashlib.sha256()
    with local(source) as f,spool.open("xb") as g:
        while b:=f.read(CHUNK):
            actual.update(b)
            g.write(b)
    require(actual.hexdigest()==sha,"compressed input SHA-256 mismatch")
    n=0
    uncompressed=hashlib.sha256()
    with gzip.open(spool,"rb") as f,raw.open("xb") as g:
        while b:=f.read(CHUNK):
            n+=len(b)
            require(n<=SIZE,"input exceeds exact Lite raw-disk size")
            uncompressed.update(b)
            if b.count(0)==len(b):
                g.seek(len(b),os.SEEK_CUR)
            else:
                g.write(b)
        require(n==SIZE,"input shorter than exact Lite raw-disk size")
        g.truncate(n)
    return raw,uncompressed.hexdigest()


def recover(source,sha,out):
    require(re.fullmatch(r"[0-9a-f]{64}",sha),"supply exact trusted compressed SHA-256")
    out=out.absolute()
    require(out.parent.resolve(strict=True)==out.parent and not os.path.lexists(out)
            and out.parts[1:2] not in (("dev",),("sys",),("proc",)),
            "output must be a new regular directory under a canonical local parent")
    with tempfile.TemporaryDirectory(prefix=".duolite-rescue-",dir=out.parent) as d:
        work=Path(d)
        raw,original_raw=extract_exact(source,sha,work)
        with local(raw) as f:
            ids=layout(f)
            lo,hi=PARTS[1][0]*S,PARTS[2][0]*S
            after_b=(PARTS[2][0]+PARTS[2][1])*S
            used=root_used(f,lo)
            n=(used+4095)&~4095
            require(zero_extent(f,lo+used,hi),"foreign unexplained bytes after root A")
            if not zero_extent(f,hi,after_b):
                state="already seeded" if pread(f,hi,4)==DZ and hash_extent(f,lo,n)==hash_extent(f,hi,n) else "unexpected nonblank/mismatched"
                raise ValueError(f"root B is {state}; rescue only supports exact known blank-B defect")
            fingerprint=(pread(f,0,34*S),pread(f,SIZE-33*S,33*S))
            sq=work/"root-A.squashfs"
            with sq.open("xb") as s:
                for pos in range(0,n,CHUNK):
                    s.write(pread(f,lo+pos,min(CHUNK,n-pos)))
        boot=verify_boot(raw,ids,work)
        marker=read_root_markers(sq)
        # Owned scratch only. No partition or block-device open is permitted.
        with raw.open("r+b") as f,local(sq) as s:
            f.seek(hi)
            while b:=s.read(CHUNK):
                f.write(b)
        pairs=check_pairs(raw,sq)
        with local(raw) as f:
            require(fingerprint==(pread(f,0,34*S),pread(f,SIZE-33*S,33*S)),"GPT changed during rescue")
            require(zero_extent(f,hi+n,after_b),"root B has unexpected trailing bytes")
        stage=work/"deliverable"
        stage.mkdir(mode=0o700)
        artifact=stage/"banana-duolite-offline-ab-recovered.img.gz"
        with local(raw) as f,artifact.open("xb") as dst:
            raw_sha=hash_extent(f,0,SIZE)
            with gzip.GzipFile(fileobj=dst,filename="",mode="wb",compresslevel=6,mtime=0) as g:
                while b:=f.read(CHUNK):
                    g.write(b)
        with local(artifact) as g:
            gz_sha=hashlib.file_digest(g,"sha256").hexdigest()
        with gzip.open(artifact,"rb") as f:
            replay=hashlib.sha256()
            size=0
            while b:=f.read(CHUNK):
                size+=len(b)
                replay.update(b)
            require(size==SIZE and replay.hexdigest()==raw_sha,"corrected gzip failed full round trip")
        receipt={"input_compressed_sha256":sha,"input_raw_sha256":original_raw,"output_raw_sha256":raw_sha,
                 "output_compressed_sha256":gz_sha,"output_compressed_file":artifact.name,
                 "gpt_unchanged":True,"repair_scope":"offline blank B only","slots":pairs,"boot":boot,
                 "identity":marker,"physical_boot_verified":False}
        (stage/"receipt.json").write_text(json.dumps(receipt,indent=2,sort_keys=True)+"\n")
        (stage/(artifact.name+".sha256")).write_text(f"{gz_sha}  {artifact.name}\n")
        require(not os.path.lexists(out),"output appeared during offline generation")
        stage.rename(out)
        print(json.dumps(receipt,sort_keys=True))


def main():
    p=argparse.ArgumentParser(description=__doc__)
    sub=p.add_subparsers(dest="mode",required=True)
    v=sub.add_parser("verify"); v.add_argument("raw",type=Path); v.add_argument("squashfs",type=Path); v.add_argument("--gzip",type=Path)
    r=sub.add_parser("recover"); r.add_argument("input",type=Path); r.add_argument("--sha256",required=True)
    r.add_argument("--output",type=Path,required=True)
    a=p.parse_args()
    try:
        if a.mode=="verify":
            result=check_pairs(a.raw,a.squashfs)
            if a.gzip is not None:
                check_gzip(a.raw,a.gzip)
                result["gzip_matches_verified_raw"]=True
            print(json.dumps(result,sort_keys=True))
        else:
            recover(a.input,a.sha256,a.output)
    except (OSError,ValueError,zlib.error) as e:
        p.exit(1,str(e)+"\n")


if __name__=="__main__":
    main()
