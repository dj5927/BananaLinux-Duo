#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Duo Lite internal-install development tool. Real hardware is read-only.

The only write backend is a new, ordinary disk-image file. Not an Android
installer, not a production firmware or an OTA updater.
"""
from __future__ import annotations
import argparse
from dataclasses import asdict, dataclass, replace
import hashlib
import json
import os
from pathlib import Path
import re
import stat
import struct
import sys
import uuid
import zlib

SECTOR = 512
MIB = 1 << 20
GIB = 1 << 30
ALIGN = MIB // SECTOR
BOOT = 256 * MIB // SECTOR
ROOT = GIB // SECTOR
MIN_DATA = 6 * GIB // SECTOR
MIN_ANDROID = 8 * GIB // SECTOR
BASIC = 'ebd0a0a2-b9e5-4433-87c0-68b6b72699c7'
LINUX = '0fc63daf-8483-4772-8e79-3d69d8477de4'
ESP = 'c12a7328-f81f-11d2-ba4b-00a0c93ec93b'
LABELS = ('banana-int-boot', 'banana-int-root-a', 'banana-int-root-b', 'banana-int-data')
COMPAT = {'retroidpocket,duolite', 'qcom,sm6125'}
HEADER = struct.Struct('<8sIIIIQQQQ16sQIII')
ENTRY = struct.Struct('<16s16sQQQ72s')
DTB = 'sm6125-retroid-pocket-duo-lite.dtb'
ROOT_OPTIONS = 'rootfstype=squashfs ro rootwait console=ttyMSM0,115200n8 console=tty0 loglevel=7 ignore_loglevel printk.time=1 sysctl.kernel.firmware_config.ignore_sysfs_fallback=1'

class Refusal(ValueError): pass

def need(condition, message):
    if not condition: raise Refusal(message)

def align_up(n): return (n + ALIGN - 1) // ALIGN * ALIGN

def align_down(n): return n // ALIGN * ALIGN

def uid(b): return str(uuid.UUID(bytes_le=b))
def raw_uid(s): return uuid.UUID(s).bytes_le

def crc(x): return zlib.crc32(x) & 0xffffffff

def pread(fd, offset, size):
    b = os.pread(fd, size, offset)
    need(len(b) == size, 'short disk read')
    return b

def canonical_file(path):
    p = Path(path).absolute()
    need(p.resolve(strict=True) == p, 'canonical regular file required; no symlinks')
    need(stat.S_ISREG(p.lstat().st_mode), 'ordinary file required; block devices are forbidden')
    return p

def open_file(path):
    p = canonical_file(path)
    fd = os.open(p, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK | os.O_CLOEXEC)
    if not stat.S_ISREG(os.fstat(fd).st_mode):
        os.close(fd)
        raise Refusal('ordinary file required')
    return fd

@dataclass(frozen=True)
class Partition:
    number: int
    type: str
    id: str
    start: int
    end: int
    flags: int
    name: str
    @property
    def sectors(self): return self.end - self.start + 1

@dataclass(frozen=True)
class GPT:
    sectors: int
    first: int
    last: int
    disk_id: str
    entries: int
    partitions: tuple[Partition, ...]
    table_padding_zero: bool = True

    def manifest(self):
        return dict(sectors=self.sectors, first=self.first, last=self.last,
                    disk_id=self.disk_id, entries=self.entries, table_padding_zero=self.table_padding_zero,
                    partitions=[asdict(p) for p in self.partitions])

    def fingerprint(self):
        return hashlib.sha256(json.dumps(self.manifest(),sort_keys=True,separators=(',',':')).encode()).hexdigest()


def read_gpt(fd, sectors):
    need(sectors >= 4096, 'disk too small')
    m = pread(fd, 0, SECTOR)
    need(m[510:512] == b'\x55\xaa' and m[450] == 0xee and not any(m[462:510]),
         'not an exclusive protective GPT MBR; hybrid/MBR refused')
    # Retroid's stock SM6125 eMMC uses a saturated protective MBR length
    # even on disks smaller than 2 TiB. Trust neither variant for geometry:
    # both GPT headers, usable bounds and tables are independently verified.
    start, count = struct.unpack_from('<II',m,454)
    need(start == 1 and count in (min(sectors-1,0xffffffff),0xffffffff), 'protective MBR bounds invalid')
    def header(where):
        h = pread(fd, where * SECTOR, SECTOR)
        magic, version, sz, hcrc, reserved, here, other, first, last, disk, at, count, width, tcrc = HEADER.unpack_from(h)
        need((magic,version,sz,reserved,here,width)==(b'EFI PART',0x10000,92,0,where,128), 'unsupported GPT header')
        need(1 <= count <= 1024 and count*width % SECTOR == 0, 'unsupported GPT table size')
        n = count*width//SECTOR
        # Qualcomm stock: 88 entries in 32 reserved sectors, leaving ten
        # sectors of padding on each side. The backup array begins directly
        # after last usable LBA, not necessarily immediately before its header.
        need(other == (sectors-1 if where==1 else 1) and at == (2 if where==1 else last+1), 'unexpected GPT array location')
        need(2+n <= first <= last and last+1+n <= sectors-1 and any(disk), 'bad GPT usable bounds')
        gap=(first-2-n) if where==1 else (sectors-1-at-n)
        need(0<=gap<=32, 'unsupported GPT reserved array geometry')
        raw=bytearray(h[:sz]); raw[16:20]=b'\0'*4
        need(crc(raw)==hcrc, 'GPT header CRC mismatch')
        table=pread(fd,at*SECTOR,count*width)
        need(crc(table)==tcrc, 'GPT table CRC mismatch')
        padding=pread(fd,(at+n)*SECTOR,gap*SECTOR)
        return first,last,uid(disk),count,table,not any(padding)
    first,last,disk,count,table,pad1=header(1)
    backup=header(sectors-1)
    need(backup[:5]==(first,last,disk,count,table), 'primary/backup GPT disagree')
    padding_zero=pad1 and backup[5]
    parts=[]
    for i in range(count):
        row=table[i*128:(i+1)*128]
        t,u,a,b,flags,name=ENTRY.unpack(row)
        if not any(t):
            need(not any(row), 'non-empty unused GPT entry')
            continue
        need(any(u) and first<=a<=b<=last, 'partition outside usable disk')
        name=name.decode('utf-16le').rstrip('\0')
        need(name and '\0' not in name and not any(ord(c)<32 for c in name), 'invalid partition name')
        parts.append(Partition(i+1,uid(t),uid(u),a,b,flags,name))
    need(len(set(p.id for p in parts))==len(parts) and disk not in {p.id for p in parts}, 'duplicate partition UUID')
    ordered=sorted(parts,key=lambda p:p.start)
    need(all(a.end < b.start for a,b in zip(ordered,ordered[1:])), 'overlapping GPT partitions')
    return GPT(sectors,first,last,disk,count,tuple(parts),padding_zero)


def inspect_file(path):
    fd=open_file(path)
    try:
        size=os.fstat(fd).st_size
        need(size%SECTOR==0,'unaligned image length')
        return read_gpt(fd,size//SECTOR)
    finally: os.close(fd)


def read_text(path): return Path(path).read_text().strip()

def collect_live():
    """Read only the exact Lite board and eMMC GPT. Never trusts a guessed /dev/sda."""
    s=Path('/sys/class/block')
    compat=Path('/sys/firmware/devicetree/base/compatible').read_bytes().rstrip(b'\0').decode().split('\0')
    need(COMPAT.issubset(compat) and not any('plus' in c.lower() for c in compat),'not an exact Duo Lite SM6125')
    candidates=[p for p in s.glob('mmcblk*') if re.fullmatch(r'mmcblk\d+',p.name) and (p/'device/type').is_file() and read_text(p/'device/type')=='MMC' and read_text(p/'removable')=='0']
    need(len(candidates)==1,'cannot uniquely identify internal eMMC')
    p=candidates[0]; name=p.name
    need(read_text(p/'queue/logical_block_size')=='512','only verified 512-byte logical sectors accepted')
    need(read_text(p/'ro')=='0','internal eMMC reports read-only')
    target_ids={read_text(p/'dev')}
    for child in s.glob(name+'p*'):
        if (child/'partition').is_file(): target_ids.add(read_text(child/'dev'))
    mi=[line.split() for line in Path('/proc/self/mountinfo').read_text().splitlines()]
    need(all(len(row)>6 for row in mi),'invalid mount table')
    root=[r[2] for r in mi if r[4]=='/']
    need(len(root)==1,'running root unknown')
    root_path=(Path('/sys/dev/block')/root[0]).resolve(strict=True)
    need(root_path.parent.name.startswith('mmcblk') and read_text(s/root_path.parent.name/'device/type')=='SD','boot from an external SD card first')
    need(not any(r[2] in target_ids for r in mi),'internal storage is mounted or running')
    # Mapped Android storage and swap are refused; never traverse their block devices.
    for child in s.glob(name+'p*'):
        if (child/'holders').is_dir(): need(not any((child/'holders').iterdir()),'internal partition has a mapped holder')
    for line in Path('/proc/swaps').read_text().splitlines()[1:]:
        need(not line.split()[0].startswith('/dev/'+name),'internal storage is swap')
    device=Path('/dev')/name
    sb=device.lstat(); need(stat.S_ISBLK(sb.st_mode),'unexpected internal device type')
    need(f'{os.major(sb.st_rdev)}:{os.minor(sb.st_rdev)}'==read_text(p/'dev'),'device major/minor mismatch')
    fd=os.open(device,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK|os.O_CLOEXEC)
    try:
        actual=os.fstat(fd)
        need(stat.S_ISBLK(actual.st_mode) and actual.st_rdev==sb.st_rdev,'device identity changed')
        g=read_gpt(fd,int(read_text(p/'size')))
    finally: os.close(fd)
    return {'mode':'read-only','board':'duolite','compatible':compat,'storage':'eMMC','running_from':'SD','device':str(device),
            'mounted_internal':False,'android_update_state':'unknown (requires verification in Android)',
            'layout':g.manifest(),'fingerprint':g.fingerprint(), 'write_supported':False}


def plan(g, android_gib, *, synthetic_ids=None):
    """First-install only. Refuse any trailing partition or previous Linux install."""
    need(type(android_gib) is int and android_gib >= MIN_ANDROID*SECTOR//GIB,'Android reserve must be an integer >= 8 GiB (development floor, not measured OTA headroom)')
    userdata=[p for p in g.partitions if p.name=='userdata']
    need(len(userdata)==1,'exactly one Android userdata partition required')
    ud=userdata[0]
    need(all(p.end<ud.start and p.number<ud.number for p in g.partitions if p!=ud),'unexpected trailing partition or prior Linux installation; never erase it')
    need(ud.start%(4096//SECTOR)==0,'userdata start is not 4 KiB-aligned')
    need(g.table_padding_zero,'nonzero data in reserved GPT padding; refuse changes')
    entry_count=g.entries
    if ud.number+4>entry_count:
        # Only expand within already reserved, verified-zero storage; never
        # shift existing partitions or the usable disk boundaries.
        capacity=min(g.first-2,g.sectors-1-(g.last+1))*SECTOR//128
        need(entry_count<128 and ud.number+4<=128 and capacity>=128,
             'GPT has insufficient free entries and reserved space')
        entry_count=128
    need(ud.sectors>android_gib*GIB//SECTOR,'requested Android allocation does not shrink userdata')
    # Preserve the stock userdata starting LBA exactly (Retroid starts on
    # a 512 KiB boundary). Only align the new end and subsequent partitions.
    end=align_up(ud.start+android_gib*GIB//SECTOR)
    cursor=end
    limit=align_down(min(ud.end+1,g.last+1))
    need(limit-cursor >= BOOT+2*ROOT+MIN_DATA,'not enough space within existing userdata for boot, A/B, and 6 GiB data')
    updated=replace(ud,end=end-1)
    # IDs intentionally differ from the SD and remain stable in the plan.
    occupied={p.id for p in g.partitions}|{g.disk_id}
    if synthetic_ids is not None: need(len(synthetic_ids)==4 and all(str(uuid.UUID(x))==x and uuid.UUID(x).int for x in synthetic_ids),'invalid synthetic partition UUIDs')
    parts=[]
    for i,(name,typ,length) in enumerate(zip(LABELS,(ESP,LINUX,LINUX,BASIC),(BOOT,ROOT,ROOT,limit-cursor-BOOT-2*ROOT)),1):
        ident=str(uuid.uuid4()) if synthetic_ids is None else synthetic_ids[i-1]; need(ident not in occupied,'UUID collision'); occupied.add(ident)
        parts.append(Partition(ud.number+i,typ,ident,cursor,cursor+length-1,0,name)); cursor+=length
    result=replace(g,entries=entry_count,partitions=tuple(updated if p==ud else p for p in g.partitions)+tuple(parts))
    return result,ud


def boot_entries(g):
    found={p.name:p for p in g.partitions}
    need(set(LABELS)<=found.keys(),'internal layout missing')
    result={}
    for s in ('a','b'):
        root=found['banana-int-root-'+s]
        result[f'loader/entries/banana-internal-{s}.conf']=(f'title BananaOS Duo Lite (internal slot {s})\nlinux /{s}/Image\ndevicetree /{s}/{DTB}\noptions root=PARTUUID={root.id} {ROOT_OPTIONS}\n')
    result['loader/loader.conf']='default banana-internal-a.conf\ntimeout 0\n'
    return result


def encode_gpt(g):
    n=g.entries*128//SECTOR
    table=bytearray(g.entries*128)
    for p in g.partitions:
        label=p.name.encode('utf-16le'); need(len(label)<=72,'GPT name too long')
        ENTRY.pack_into(table,(p.number-1)*128,raw_uid(p.type),raw_uid(p.id),p.start,p.end,p.flags,label.ljust(72,b'\0'))
    def head(where,other,at):
        h=bytearray(SECTOR); HEADER.pack_into(h,0,b'EFI PART',0x10000,92,0,0,where,other,g.first,g.last,raw_uid(g.disk_id),at,g.entries,128,crc(table)); struct.pack_into('<I',h,16,crc(h[:92])); return bytes(h)
    backup_at=g.last+1
    need(g.first>=2+n and backup_at+n<=g.sectors-1,'GPT arrays exceed reserved space')
    return ((1,head(1,g.sectors-1,2)),(2,bytes(table)),(backup_at,bytes(table)),(g.sectors-1,head(g.sectors-1,1,backup_at)))


def pwrite_exact(fd, data, off):
    while data:
        n=os.pwrite(fd,data,off); need(n>0,'short disk write'); data=data[n:]; off+=n


def digest_extent(fd,start,length):
    h=hashlib.sha256()
    while length:
        n=min(length,MIB); h.update(pread(fd,start,n)); start+=n; length-=n
    return h.hexdigest()


def simulate(source, output, android_gib, *, synthetic_ids=None):
    """Create a NEW sparse GPT image. Only regular input/output files.

    Copies the pre-userdata prefix byte-for-byte (except primary GPT metadata).
    Old userdata intentionally does not carry over. Internal partitions are blank;
    BLS entries are returned as staged text, not a bootable image.
    """
    src=open_file(source)
    target=None
    try:
        size=os.fstat(src).st_size; need(size%SECTOR==0,'bad image size')
        old=read_gpt(src,size//SECTOR); new,ud=plan(old,android_gib,synthetic_ids=synthetic_ids)
        out=Path(output).absolute(); need(out.parent.resolve(strict=True)==out.parent,'canonical output parent required')
        need(out.suffix=='.img','output must end in .img')
        target=os.open(out,os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW|os.O_CLOEXEC,0o600)
        need(stat.S_ISREG(os.fstat(target).st_mode),'not an ordinary output file')
        os.ftruncate(target,size)
        limit=ud.start*SECTOR
        # Sparse-safe prefix copy; all original GPT bytes, MBR and earlier Android data.
        pos=0
        while pos<limit:
            k=min(MIB,limit-pos); b=pread(src,pos,k)
            if b.count(0)!=len(b): pwrite_exact(target,b,pos)
            pos+=k
        for at,data in encode_gpt(new): pwrite_exact(target,data,at*SECTOR)
        os.fsync(target); os.close(target); target=None
        verify=open_file(out)
        try:
            need(read_gpt(verify,new.sectors)==new,'GPT disk readback mismatch')
            for p in old.partitions:
                if p!=ud:
                    need(digest_extent(src,p.start*SECTOR,p.sectors*SECTOR)==digest_extent(verify,p.start*SECTOR,p.sectors*SECTOR),f'protected partition changed: {p.name}')
            # Also protect unused gaps outside the primary GPT metadata.
            begin=new.first*SECTOR
            length=ud.start*SECTOR-begin
            need(digest_extent(src,begin,length)==digest_extent(verify,begin,length),'protected pre-userdata prefix changed')
            need(pread(src,0,SECTOR)==pread(verify,0,SECTOR),'protective MBR changed')
        finally: os.close(verify)
        return {'mode':'simulation-only','bootable':False,'input_fingerprint':old.fingerprint(),'output_fingerprint':new.fingerprint(),'userdata_erased':True,'layout':new.manifest(),'staged_bls':boot_entries(new)}
    finally:
        os.close(src)
        if target is not None: os.close(target)


def main():
    p=argparse.ArgumentParser(description=__doc__)
    sub=p.add_subparsers(dest='command',required=True)
    sub.add_parser('inspect-live',help='read-only exact Lite board and eMMC preflight')
    f=sub.add_parser('plan-live',help='read-only proposed geometry; does not authorize installation'); f.add_argument('--android-gib',type=int,required=True)
    f=sub.add_parser('inspect-image'); f.add_argument('image')
    f=sub.add_parser('plan-image'); f.add_argument('image'); f.add_argument('--android-gib',type=int,required=True)
    f=sub.add_parser('simulate'); f.add_argument('input'); f.add_argument('output'); f.add_argument('--android-gib',type=int,required=True)
    a=p.parse_args()
    try:
        if a.command=='inspect-live': res=collect_live()
        elif a.command=='plan-live':
            res=collect_live(); d=res['layout']; g=GPT(d['sectors'],d['first'],d['last'],d['disk_id'],d['entries'],tuple(Partition(**i) for i in d['partitions']),d['table_padding_zero']); new,_=plan(g,a.android_gib)
            res['proposed_layout']=new.manifest(); res['staged_bls']=boot_entries(new); res['userdata_would_be_erased']=True
            res['blockers']=['Android snapshot/OTA state unknown', 'Android and Linux backups/recovery not verified', 'Internal root boot and OTA integration not qualified']; res['write_supported']=False
        elif a.command=='inspect-image': g=inspect_file(a.image); res={'layout':g.manifest(),'fingerprint':g.fingerprint()}
        elif a.command=='plan-image':
            g=inspect_file(a.image); new,ud=plan(g,a.android_gib); res={'mode':'simulation-only','userdata_erased':True,'layout':new.manifest(),'staged_bls':boot_entries(new)}
        else: res=simulate(a.input,a.output,a.android_gib)
        print(json.dumps(res,indent=2,ensure_ascii=False))
    except (Refusal,OSError,ValueError,UnicodeError,struct.error) as e:
        print('internal installer: refused: '+str(e),file=sys.stderr); return 2
    return 0

if __name__=='__main__': sys.exit(main())
