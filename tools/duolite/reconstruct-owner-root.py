#!/usr/bin/env python3
"""Experimental owner-PC reconstruction. No device paths, network, or OTA enable."""
import argparse
import hashlib
import json
import os
import posixpath
from pathlib import Path, PurePosixPath
import re
import resource
import shutil
import stat
import struct
import subprocess
import sys
import tempfile

FAMILY="duolite-rgds-v1"
VERSION="0.8.0.41-beta1"
FORMAT="duolite-owner-root-prototype-v1"
TOOLS_VERSION="4.6.1"
MAX_SLOT=1024**3
MAX_HEADER=64*1024**2
MAX_PSEUDO=3*1024**3
MARKER=b"#\n# START OF DATA - DO NOT MODIFY\n#\n"
FW_ROOTS=("lib/firmware","usr/lib/firmware")
OWNER_META=("etc/banana/board","etc/banana/update-family","etc/banana/release")
HERE=Path(__file__).resolve().parent

class Reject(ValueError): pass

def require(ok, why):
    if not ok: raise Reject(why)

def hash_stream(f,n=None,out=None):
    h=hashlib.sha256()
    remaining=n
    while remaining is None or remaining:
        b=f.read(min(1024**2,remaining) if remaining is not None else 1024**2)
        if not b:
            require(remaining is None,"truncated pseudo data")
            break
        h.update(b)
        if out is not None: out.write(b)
        if remaining is not None: remaining-=len(b)
    return h.hexdigest()

def digest(p):
    with p.open("rb") as f: return hash_stream(f)

def regular(p):
    p=Path(p).absolute()
    require(p.resolve(strict=True)==p and stat.S_ISREG(p.lstat().st_mode),"expected canonical regular file (not device/link)")
    return p

def hexhash(value):
    return isinstance(value,str) and re.fullmatch(r"[0-9a-f]{64}",value) is not None

def integer(value,lo,hi):
    return type(value) is int and lo<=value<=hi

def canonical(path,root=False):
    if root and path=="/": return path
    require(path and not path.startswith("/") and not any(c in path for c in ("\x00","\n","\r","\t")),"unsafe pseudo path")
    require(all(p not in ("",".","..") for p in path.split("/")),"non-canonical pseudo path")
    return path

def split_path(line):
    # The tool escapes whitespace and backslash in pseudo filenames.
    path=[]; pos=0
    while pos<len(line):
        c=line[pos]; pos+=1
        if c=="\\":
            require(pos<len(line),"invalid pseudo escaping")
            path.append(line[pos]);pos+=1
        elif c==" ": break
        else: path.append(c)
    require(pos<len(line),"missing pseudo type")
    return canonical("".join(path),root=True),line[pos:]

def parent_paths(path):
    return ["/"]+[str(p) for p in reversed(PurePosixPath(path).parents) if str(p)!="."]

def metadata(fields):
    require(len(fields)>=4 and all(re.fullmatch(r"[0-9]+",x) for x in (fields[0],fields[2],fields[3])) and re.fullmatch(r"[0-7]{1,4}",fields[1]),"invalid inode metadata")
    stamp,mode,uid,gid=int(fields[0]),int(fields[1],8),int(fields[2]),int(fields[3])
    require(stamp<=0xffffffff and uid<=0xffffffff and gid<=0xffffffff,"inode metadata exceeds format")
    return stamp,mode,uid,gid

class Pseudo:
    def __init__(self,path):
        self.path=path
        self.entries={}
        self.attrs={}
        self.lines=[]
        self.data_start=0
        self.data_bytes=0
        segments=[]
        with path.open("rb") as f:
            while True:
                line=f.readline(1024**2)
                require(line and line.endswith(b"\n") and f.tell()<=MAX_HEADER,"invalid pseudo header")
                if line==b"#\n":
                    require(f.read(len(MARKER)-2)==MARKER[2:],"unexpected pseudo data separator")
                    self.data_start=f.tell();break
                require(b"\x00" not in line,"NUL in pseudo metadata")
                self.lines.append(line)
                name,record=split_path(line[:-1].decode("utf-8"))
                parts=record.split(" ",1)
                require(len(parts)==2,"invalid pseudo definition")
                kind,tail=parts
                # Never accept F/f (execute command) or arbitrary pseudo operations.
                require(kind in {"D","R","S","L","B","C","I","x"},"unsupported or executable pseudo definition")
                if kind=="x":
                    require("=" in tail,"invalid xattr")
                    attr=tail.split("=",1)[0]
                    require(attr and (name,attr) not in self.attrs,"duplicate xattr")
                    self.attrs[(name,attr)]=tail;continue
                require(name not in self.entries,"duplicate pseudo path")
                fields=tail.split()
                if kind=="L":
                    target,left=split_path(tail+" x")
                    require(left=="x" and target!="/","invalid hardlink target")
                    self.entries[name]=(kind,target)
                else:
                    md=metadata(fields)
                    if kind=="R":
                        require(len(fields)==7 and all(x.isdecimal() for x in fields[4:]),"invalid regular record")
                        size,offset,sparse=map(int,fields[4:])
                        require(size<=MAX_PSEUDO and offset<=MAX_PSEUDO and sparse in (0,1),"invalid regular data range")
                        self.entries[name]=(kind,*md,size,offset,sparse)
                        segments.append((offset,size,name))
                    elif kind=="D":
                        require(len(fields)==4,"invalid directory record");self.entries[name]=(kind,*md)
                    elif kind=="S":
                        # preserve target exactly, including absolute Linux links; never follow on host.
                        target=tail.split(" ",4)
                        require(len(target)==5 and target[4] and "\x00" not in target[4],"invalid symlink")
                        self.entries[name]=(kind,*md,target[4])
                    elif kind in ("B","C"):
                        require(len(fields)==6 and all(x.isdecimal() for x in fields[4:]),"invalid device record")
                        self.entries[name]=(kind,*md,*map(int,fields[4:]))
                    else:
                        require(len(fields)==5 and fields[4] in ("f","s"),"invalid special inode")
                        self.entries[name]=(kind,*md,fields[4])
            require(self.entries.get("/",("",))[0]=="D","no root directory")
            for name,record in self.entries.items():
                if name=="/": continue
                require(all(self.entries.get(p,("",))[0]=="D" for p in parent_paths(name)),"non-directory ancestor")
                if record[0]=="L":
                    require(record[1] in self.entries and self.entries[record[1]][0]!="L","invalid hardlink referent")
            require(all(name in self.entries for name,_ in self.attrs),"xattr on nonexistent path")
            # Every byte in the raw data section must be accounted for.
            current=0
            for offset,size,name in sorted(segments):
                require(offset==current,"overlapping or unaccounted pseudo data")
                current+=size
            self.data_bytes=current
            require(path.stat().st_size==self.data_start+self.data_bytes,"unexpected trailing data")
    def read(self,name,max_size=4096):
        r=self.entries.get(name,("",))
        require(r[0]=="R" and r[5]<=max_size,"missing/oversize regular metadata file")
        with self.path.open("rb") as f:
            f.seek(self.data_start+r[6]); data=f.read(r[5])
        require(len(data)==r[5],"truncated metadata")
        return data
    def file_hash(self,name,out=None):
        r=self.entries[name]; require(r[0]=="R","not a regular file")
        with self.path.open("rb") as f:
            f.seek(self.data_start+r[6]); return hash_stream(f,r[5],out)
    def semantics(self):
        result={}
        for name,r in self.entries.items():
            result[name]= r[:6]+(r[7],self.file_hash(name)) if r[0]=="R" else r
        return result

def check_root(pseudo,version):
    require(pseudo.entries["/"][3:5]==(0,0),"root ownership not root:root")
    for name,value in (("board","duolite"),("update-family",FAMILY),("release",version)):
        require(pseudo.read("etc/banana/"+name)==(value+"\n").encode(),"wrong board/family/version")
    require(not any("etc/banana/"+name in pseudo.entries for name in ("update-enabled","private-ota-enabled","private-ota-identity.json","private-ota-public.pem")),
            "OTA enable/identity marker forbidden in normal owner reconstruction")

def image_info(path):
    with path.open("rb") as f: hdr=f.read(96)
    require(len(hdr)==96,"short SquashFS header")
    mag,_,stamp,block,_,comp,log,flags,_,major,minor=struct.unpack_from("<5I6H",hdr)
    used=struct.unpack_from("<Q",hdr,40)[0]
    require(mag==0x73717368 and (major,minor)==(4,0) and comp==5 and block==(1<<log) and 4096<=block<=1024**2,"not supported SquashFS4 LZ4")
    require(96<=used<=path.stat().st_size<=MAX_SLOT,"invalid root size")
    # Known standard compression/export/xattr flags only; fail closed on a new profile.
    require(flags==1216,"unsupported SquashFS build flags")
    return stamp,block,flags

def run(argv,limit=None,timeout=600,quiet=True):
    def bound():
        if limit is not None: resource.setrlimit(resource.RLIMIT_FSIZE,(limit,limit))
    result=subprocess.run([str(x) for x in argv],stdout=subprocess.PIPE,stderr=subprocess.PIPE,
        timeout=timeout,preexec_fn=bound,check=False)
    require(result.returncode==0,"local squashfs tool refused reconstruction")
    return result.stdout

def tool_version(tool,kind):
    # unsquashfs 4.6.1 prints -version successfully but exits 1.
    version=subprocess.run([str(tool),"-version"],capture_output=True,timeout=10)
    require(version.returncode in ((0,1) if kind=="unsquashfs" else (0,)) and
            re.match(kind.encode()+rb" version "+re.escape(TOOLS_VERSION.encode())+rb"(?:\s|$)",version.stdout),
            "unqualified squashfs-tools version")

def export_pseudo(tool,image,out,limit,paths=()):
    args=[tool,"-processors","1","-data-queue","16","-frag-queue","16","-strict-errors"]
    if paths: args+=["-no-wildcards","-match"]
    args+=["-pf",out,image,*paths]
    run(args,limit)

def load_manifest(path,approval_hash,version=VERSION):
    require(hexhash(approval_hash) and digest(path)==approval_hash,"manifest does not match independently approved SHA-256")
    require(path.stat().st_size<=65536,"manifest too large")
    def no_duplicates(items):
        result={}
        for key,value in items:
            require(key not in result,"duplicate manifest key")
            result[key]=value
        return result
    data=json.loads(path.read_bytes(),object_pairs_hook=no_duplicates)
    require(type(data) is dict and set(data)=={"format","family","version","clean_sha256","clean_bytes","clean_pseudo_limit","root_limit","owner_sha256","owner_bytes"},"invalid manifest fields")
    require(data["format"]==FORMAT and data["family"]==FAMILY and data["version"]==version,"wrong manifest family/version")
    require(hexhash(data["clean_sha256"]) and hexhash(data["owner_sha256"]),"invalid manifest digest")
    require(integer(data["clean_bytes"],4096,MAX_SLOT) and integer(data["owner_bytes"],4096,MAX_SLOT) and
            integer(data["clean_pseudo_limit"],4096,MAX_PSEUDO) and integer(data["root_limit"],4096,MAX_SLOT),"invalid manifest resource limits")
    return data

def verify_clean(base,policy,version=VERSION):
    check_root(base,version)
    requirements={entry["path"]: entry for entry in policy["firmware"]}
    require(len(requirements)==len(policy["firmware"]),"duplicate approved firmware")
    for path,entry in requirements.items():
        canonical(path)
        require(re.fullmatch(r"lib/firmware/[A-Za-z0-9._+-]+(?:/[A-Za-z0-9._+-]+)*",path) is not None,
                "invalid firmware policy path")
        require(entry["uid"]==0 and entry["gid"]==0 and entry["mode"]=="644" and
                integer(entry["bytes"],1,64*1024**2) and hexhash(entry["sha256"]),
                "invalid firmware policy metadata")
        require(path not in base.entries,"firmware already present in clean root")
        require(all(base.entries.get(p,("",))[0]=="D" and base.entries[p][3:5]==(0,0) and not base.entries[p][2]&0o022
            for p in parent_paths(path)),"firmware path ancestor is not safe owned directory")
    for path,r in base.entries.items():
        if any(path.casefold()==p or path.casefold().startswith(p+"/") for p in FW_ROOTS):
            require(r[0]=="D","non-directory firmware payload in clean root")
        if r[0]=="S":
            target=posixpath.normpath(posixpath.join("/"+str(PurePosixPath(path).parent),r[-1])).lstrip("/").casefold()
            require(not any(target==p or target.startswith(p+"/") for p in FW_ROOTS),"firmware symlink alias in clean root")
    result=base.semantics()
    forbidden={entry["sha256"] for entry in requirements.values()}
    require(not any(r[0]=="R" and r[-1] in forbidden for r in result.values()),"approved firmware bytes found at another clean path")
    return requirements,result

def verify_and_merge(base,owner,requirements,out):
    allowed=set(requirements)
    expected=base.semantics()
    additions=[]
    offset=base.data_bytes
    for name in sorted(allowed):
        p=requirements[name];r=owner.entries.get(name,("",))
        require(r[0]=="R" and r[2:6]==(int(p["mode"],8),p["uid"],p["gid"],p["bytes"]) and r[7]==0,"wrong owner firmware metadata")
        require(owner.file_hash(name)==p["sha256"],"wrong owner firmware hash")
        require(not any(n==name for n,_ in owner.attrs),"unexpected firmware xattrs")
        # Numeric regular data records only; no command execution.
        additions.append(f"{name} R {r[1]} {p['mode']} {p['uid']} {p['gid']} {p['bytes']} {offset} 0\n".encode())
        offset+=p["bytes"]
        expected[name]=r[:6]+(r[7],p["sha256"])
    selected_paths=allowed|set(OWNER_META)
    require(all(name in selected_paths or (r[0]=="D" and any(name in parent_paths(f) for f in selected_paths))
        for name,r in owner.entries.items()),"unexpected owner selected-path record")
    with out.open("xb") as f:
        f.writelines(base.lines);f.writelines(additions);f.write(MARKER)
        with base.path.open("rb") as source:
            source.seek(base.data_start);hash_stream(source,base.data_bytes,f)
        for name in sorted(allowed):
            require(owner.file_hash(name,f)==requirements[name]["sha256"],"owner data changed during copy")
    merged=Pseudo(out)
    require(merged.semantics()==expected and merged.attrs==base.attrs,"merged metadata/content verification failed")
    return expected

def reconstruct(manifest,clean,owner,out,unsquash,mksquash,policy,version=VERSION):
    require(sys.platform.startswith("linux"),"owner Linux PC required")
    require(manifest["version"]==version,"version-specific owner reconstruction refused")
    clean,owner=regular(clean),regular(owner)
    out=Path(out).absolute()
    require(out.parent.resolve(strict=True)==out.parent and not out.exists() and not out.is_symlink(),"expected new private output directory")
    require(owner.stat().st_size==policy["owner_bytes"]==manifest["owner_bytes"] and
            digest(owner)==policy["owner_sha256"]==manifest["owner_sha256"],"owner root is not the approved existing slot")
    require(clean.stat().st_size==manifest["clean_bytes"] and digest(clean)==manifest["clean_sha256"],"wrong clean root")
    stamp,block,flags=image_info(clean);image_info(owner)
    tool_version(unsquash,"unsquashfs");tool_version(mksquash,"mksquashfs")
    owner_cap=MAX_HEADER+sum(entry["bytes"] for entry in policy["firmware"])
    clean_cap=manifest["clean_pseudo_limit"]
    # clean/merged/postcheck pseudo, selected owner data, candidate and reserve.
    budget=3*clean_cap+3*owner_cap+manifest["root_limit"]+32*1024**2
    require(shutil.disk_usage(out.parent).free>=budget,"insufficient local workspace (before any reconstruction)")
    available=re.search(r"^MemAvailable:\s+(\d+) kB$",Path("/proc/meminfo").read_text(),re.MULTILINE)
    require(available and int(available.group(1))>=768*1024,"insufficient Linux host memory")
    with tempfile.TemporaryDirectory(prefix=".owner-private-",dir=out.parent) as tmp:
        work=Path(tmp)
        export_pseudo(unsquash,clean,work/"clean.pf",clean_cap)
        base=Pseudo(work/"clean.pf")
        requirements,expected=verify_clean(base,policy,version)
        # Owner version itself is verified by the complete pinned root digest;
        # export only exact approved file paths, not the rest of the slot.
        export_pseudo(unsquash,owner,work/"owner.pf",owner_cap,tuple(sorted(set(requirements)|set(OWNER_META))))
        selected=Pseudo(work/"owner.pf")
        check_root(selected,policy["owner_version"])
        expected=verify_and_merge(base,selected,requirements,work/"merged.pf")
        (work/"empty").mkdir()
        result=work/"private-result";result.mkdir(mode=0o700)
        candidate=result/"rootfs.owner-local.squashfs"
        root=base.entries["/"]
        run([mksquash,work/"empty",candidate,"-pf",work/"merged.pf","-noappend","-exit-on-error","-no-progress",
             "-comp","lz4","-b",str(block),"-processors","1","-mem","128M",
             "-mkfs-time",str(stamp),"-root-time",str(root[1]),"-root-mode",format(root[2],"o"),
             "-root-uid",str(root[3]),"-root-gid",str(root[4])],manifest["root_limit"])
        require(image_info(candidate)==(stamp,block,flags),"candidate superblock profile differs")
        require(candidate.stat().st_size<=manifest["root_limit"],"candidate exceeds inactive root budget")
        export_pseudo(unsquash,candidate,work/"result.pf",clean_cap+owner_cap)
        rebuilt=Pseudo(work/"result.pf")
        check_root(rebuilt,version)
        require(rebuilt.semantics()==expected and rebuilt.attrs==base.attrs,"rebuilt metadata/content mismatch")
        # Check no source changed while tools were reading it.
        require(digest(clean)==manifest["clean_sha256"] and digest(owner)==policy["owner_sha256"],"source changed during reconstruction")
        receipt={"format":FORMAT,"family":FAMILY,"version":version,"clean_sha256":manifest["clean_sha256"],
                 "owner_sha256":manifest["owner_sha256"],"candidate_sha256":digest(candidate),
                 "candidate_bytes":candidate.stat().st_size,"firmware_entries":len(requirements),
                 "all_clean_entries_verified":len(base.entries),"physical_boot_verified":False,"ota_enabled":False,
                 "private_owner_local_only":True}
        (result/"receipt.json").write_text(json.dumps(receipt,indent=2,sort_keys=True)+"\n")
        (result/"PRIVATE-OWNER-ONLY.txt").write_text("Contains locally reconstructed firmware. Never upload or publish. No boot/OTA authorization.\n")
        require(not out.exists(),"output location appeared during reconstruction")
        result.rename(out)
    return receipt

def main():
    p=argparse.ArgumentParser()
    for name in ("manifest","clean","owner","out","unsquashfs","mksquashfs"):
        p.add_argument("--"+name,type=Path,required=True)
    p.add_argument("--approved-manifest-sha256",required=True)
    args=p.parse_args()
    policy=json.loads((HERE/"owner-alpha6-firmware-policy.json").read_text())
    manifest=load_manifest(regular(args.manifest),args.approved_manifest_sha256)
    reconstruct(manifest,args.clean,args.owner,args.out,args.unsquashfs,args.mksquashfs,policy)
    print("Private owner-local root reconstructed and compared. Not boot/OTA qualified.")

if __name__=="__main__":
    try:
        main()
    except (Reject,OSError,ValueError,subprocess.TimeoutExpired) as e:
        print("Owner reconstruction refused: "+str(e),file=sys.stderr)
        raise SystemExit(1)
