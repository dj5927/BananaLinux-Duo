#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Stage unflashable regular-file partition test payloads with synthetic UUIDs.

Uses exact Beta 64 public kernel/DTB and the locally qualified candidate
SquashFS. No disk writer, no real device plan, and no release package.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import shutil
import struct
import subprocess
import sys
from installer import (BOOT, ROOT, LABELS, SECTOR, GPT, Partition, boot_entries,
                       canonical_file, need, read_text)
from stage_root import PROFILE

KERNEL_SHA='09ed4df1078ae43f0624dff7f48dba322218bb0bf8f3e2d98ca745790fb93a59'
DTB_SHA='d8af94a455f28b2b7e273931c867750033b3d21fdd8b959238c6902da5d156e0'
DTB='sm6125-retroid-pocket-duo-lite.dtb'

def file_sha(p):
    with canonical_file(p).open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()

def run(*cmd):return subprocess.run([str(x) for x in cmd],check=True,stdout=subprocess.PIPE,stderr=subprocess.PIPE).stdout

def gpt_from_plan(plan):
    need(plan['mode']=='simulation-only' and plan['userdata_erased'] is True,'synthetic simulator JSON only; live plan forbidden')
    d=plan['layout'];g=GPT(d['sectors'],d['first'],d['last'],d['disk_id'],d['entries'],tuple(Partition(**p) for p in d['partitions']),d['table_padding_zero'])
    expected=boot_entries(g);need(expected==plan['staged_bls'],'BLS and layout mismatch')
    return g

def stage(plan_path,root,kernel,dtb,out,tools):
    plan=json.loads(canonical_file(plan_path).read_text());g=gpt_from_plan(plan)
    kernel=canonical_file(kernel);dtb=canonical_file(dtb);root=canonical_file(root)
    need(file_sha(kernel)==KERNEL_SHA and file_sha(dtb)==DTB_SHA,'not the qualified Beta 64 kernel/DTB')
    need(root.stat().st_size<=ROOT*SECTOR,'root exceeds 1 GiB slot')
    b=tools/'usr/bin';s=tools/'usr/sbin'
    need(run(b/'unsquashfs','-cat',root,'etc/banana/internal-profile')==PROFILE,'root is not the dedicated internal candidate')
    need(run(b/'unsquashfs','-cat',root,'etc/banana/board').strip()==b'duolite','wrong root board')
    for path in ('usr/libexec/banana/update','usr/libexec/banana/update-duolite-rgds'):
        need(b'Internal Duo Lite candidate: OTA not qualified' in run(b/'unsquashfs','-cat',root,path),'OTA guard missing')
    out=Path(out).absolute();need(out.parent.resolve(strict=True)==out.parent and not out.exists(),'new canonical test directory required');out.mkdir(mode=0o700)
    boot_dir=out/'boot-tree';boot_dir.mkdir()
    for slot in ('a','b'):
        d=boot_dir/slot;d.mkdir();shutil.copyfile(kernel,d/'Image');shutil.copyfile(dtb,d/DTB)
    for name,content in boot_entries(g).items():
        p=boot_dir/name;p.parent.mkdir(parents=True,exist_ok=True);p.write_text(content)
    boot=out/'boot.test.img';boot.touch(exist_ok=False)
    with boot.open('r+b') as f:f.truncate(BOOT*SECTOR)
    run(s/'mkfs.fat','-F','16','-s','8','-R','8','-n','BANANAINT',boot)
    for d in ('a','b','loader'):run(b/'mcopy','-s','-i',boot,boot_dir/d,'::/')
    run(s/'fsck.fat','-n',boot)
    back=out/'boot-readback';back.mkdir()
    for p in boot_dir.rglob('*'):
        if not p.is_file():continue
        rel=p.relative_to(boot_dir);dst=back/rel;dst.parent.mkdir(parents=True,exist_ok=True);run(b/'mcopy','-i',boot,'::/'+rel.as_posix(),dst)
        need(file_sha(dst)==file_sha(p),'FAT boot readback mismatch: '+str(rel))
    roots=[]
    original=file_sha(root)
    for slot in ('a','b'):
        f=out/('root-'+slot+'.test.img')
        with f.open('xb') as dst,root.open('rb') as src:shutil.copyfileobj(src,dst,1024*1024);dst.truncate(ROOT*SECTOR)
        with f.open('rb') as fd:
            h=hashlib.sha256();remaining=root.stat().st_size
            while remaining:
                chunk=fd.read(min(1024*1024,remaining));need(bool(chunk),'short root image');h.update(chunk);remaining-=len(chunk)
            need(h.hexdigest()==original,'root readback SHA mismatch')
            while tail:=fd.read(1024*1024):need(tail.count(0)==len(tail),'root slot padding nonzero')
        roots.append(f)
    data_part=next(p for p in g.partitions if p.name==LABELS[-1]);data=out/'data.test.img';data.touch(exist_ok=False)
    with data.open('r+b') as f:f.truncate(data_part.sectors*SECTOR)
    run(s/'mkfs.exfat','-L','BANANA-INT',data);run(s/'fsck.exfat','-n',data)
    # Avoid implying the huge sparse file has already been applied to hardware.
    result=dict(flashable=False,mode='synthetic_partition_payloads_only',reason='synthetic PARTUUIDs; no Android reset or live writer; physical internal boot and OTA unqualified',root_sha=original,boot_sha=file_sha(boot),boot_size=boot.stat().st_size,root_slot_size=roots[0].stat().st_size,data_size=data.stat().st_size)
    (out/'NOT-FLASHABLE.json').write_text(json.dumps(result,indent=2)+'\n')
    return result

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for name in ('plan','root','kernel','dtb','output'):p.add_argument(name,type=Path)
    p.add_argument('--tools',required=True,type=Path);a=p.parse_args()
    try:print(stage(a.plan,a.root,a.kernel,a.dtb,a.output,a.tools))
    except (OSError,ValueError,subprocess.CalledProcessError) as e:print('staging refused:',e,file=sys.stderr);sys.exit(2)
