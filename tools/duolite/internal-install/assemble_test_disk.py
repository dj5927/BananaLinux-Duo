#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Assemble a non-flashable test disk from a synthetic stock image and payloads.

This is the offline transaction harness; it only creates a NEW regular file.
Never pass a real eMMC backup or device node. The artificial IDs and empty
Android fixture make it unsuitable for flashing.
"""
import argparse
import errno
import hashlib
import json
import os
from pathlib import Path
import stat
import sys
from installer import (LABELS, SECTOR, GIB, need, open_file, canonical_file,
                       inspect_file, plan, simulate, pwrite_exact, pread)
from stage_partitions import gpt_from_plan

MIB=1<<20

def extents(fd,start,length):
    """Yield only data ranges within a bounded sparse ordinary file."""
    stop=start+length;pos=start
    while pos<stop:
        try: at=os.lseek(fd,pos,os.SEEK_DATA)
        except OSError as e:
            if e.errno==errno.ENXIO:return
            raise
        if at>=stop:return
        end=min(stop,os.lseek(fd,at,os.SEEK_HOLE))
        need(end>at,'invalid sparse range');yield at,end;pos=end


def copy_payload(src,dst,dest_start,length):
    for start,end in extents(src,0,length):
        while start<end:
            n=min(MIB,end-start);pwrite_exact(dst,pread(src,start,n),dest_start+start);start+=n


def verify_payload(src,dst,dest_start,length):
    # Compare union of allocated ranges, checking both sides of every range.
    # Holes on both files are guaranteed zero by the filesystem, no enormous
    # zero-filled reads needed. Include destination ranges to catch stray bytes.
    spans=list(extents(src,0,length))+[(a-dest_start,b-dest_start) for a,b in extents(dst,dest_start,length)]
    merged=[]
    for a,b in sorted(spans):
        if merged and a<=merged[-1][1]:merged[-1]=(merged[-1][0],max(merged[-1][1],b))
        else:merged.append((a,b))
    for a,b in merged:
        while a<b:
            n=min(MIB,b-a);need(pread(src,a,n)==pread(dst,dest_start+a,n),'payload readback mismatch');a+=n


def assemble(source,plan_path,payload,output):
    source=canonical_file(source);document=json.loads(canonical_file(plan_path).read_text());want=gpt_from_plan(document)
    original=inspect_file(source)
    # This harness intentionally recognizes only a named synthetic fixture, not
    # real Android partition names. It is not an eMMC dump manipulation tool.
    prior=[p for p in original.partitions if p.name!='userdata']
    need(len(prior)==86 and all(p.name==f'synthetic-protected-{p.number}' for p in prior),'only the named synthetic stock fixture is accepted')
    ids=[next(p.id for p in want.partitions if p.name==name) for name in LABELS]
    ud=next(p for p in want.partitions if p.name=='userdata');gib=ud.sectors*SECTOR//GIB
    expected,_=plan(original,gib,synthetic_ids=ids);need(expected==want,'test plan not bound to this synthetic input')
    receipt=json.loads(canonical_file(payload/'NOT-FLASHABLE.json').read_text());need(receipt['flashable'] is False and receipt['mode']=='synthetic_partition_payloads_only','not synthetic stage payloads')
    need(str(output).endswith('.test.img'),'output must have .test.img suffix')
    result=simulate(source,output,gib,synthetic_ids=ids);need(result['output_fingerprint']==want.fingerprint(),'GPT scenario changed')
    out=canonical_file(output);fd=os.open(out,os.O_RDWR|os.O_NOFOLLOW|os.O_CLOEXEC);need(stat.S_ISREG(os.fstat(fd).st_mode),'output is not ordinary file')
    try:
        for name,filename in zip(LABELS,('boot.test.img','root-a.test.img','root-b.test.img','data.test.img')):
            p=next(p for p in want.partitions if p.name==name);size=p.sectors*SECTOR;start=p.start*SECTOR
            f=open_file(payload/filename)
            try:
                need(os.fstat(f).st_size==size,'payload length mismatch for '+name)
                copy_payload(f,fd,start,size);os.fsync(fd);verify_payload(f,fd,start,size)
            finally:os.close(f)
        need(inspect_file(out)==want,'GPT changed during payload stage')
    finally:os.close(fd)
    return dict(flashable=False,mode='synthetic_complete_disk_transaction',all_partition_payload_readback=True,protected_prefix_verified=True,gpt_fingerprint=want.fingerprint())

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for n in ('stock','plan','payload','output'):p.add_argument(n,type=Path)
    a=p.parse_args()
    try:print(assemble(a.stock,a.plan,a.payload,a.output))
    except (OSError,ValueError) as e:print('test assembly refused: '+str(e),file=sys.stderr);sys.exit(2)
