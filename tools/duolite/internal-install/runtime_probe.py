#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Candidate internal boot resolver: reads verified GPT/sysfs; no disk writes.

This can be placed in a separately staged internal root, but is never enabled
in the SD firmware by this branch. Use before and after mounting boot/data.
"""
import argparse
import json
import os
from pathlib import Path
import re
import stat
import sys
from installer import COMPAT, LABELS, need, read_gpt, read_text
from boot_profile import targets, resolve

PROFILE='duolite-internal-boot-v1'


def parse_mountinfo(text):
    result=[]
    for line in text.splitlines():
        fields=line.split(); need('-' in fields and len(fields)>9,'malformed mountinfo')
        idx=fields.index('-');need(idx>=6 and len(fields)>idx+2,'malformed mountinfo fields')
        result.append(dict(dev=fields[2],root=fields[3],mount=fields[4],flags=set(fields[5].split(',')),fstype=fields[idx+1]))
    return result


def select_mount(rows, name):
    found=[r for r in rows if r['mount']==name]
    need(len(found)==1,f'{name} mount not unique')
    return found[0]


def verify_partition(gpt, record, parent):
    matches=[p for p in gpt.partitions if p.number==record['number']]
    need(len(matches)==1,'sysfs partition number is outside verified GPT')
    p=matches[0]
    need(record['parent']==parent and record['name']==parent+'p'+str(p.number),'partition is not on verified internal disk')
    need(record['start']==p.start and record['size']==p.sectors,'sysfs partition geometry disagrees with GPT')
    need(record['id'].lower()==p.id and record['label']==p.name,'sysfs PARTUUID or name disagrees with GPT')
    need(not record['holders'],'mapped holder on internal partition')
    return p


def validate(gpt, *, compatible, kind, parent, cmdline, records, mountinfo, stage):
    need(stage in ('before','after'),'unknown boot stage')
    need(COMPAT.issubset(compatible) and not any('plus' in x.lower() for x in compatible),'wrong device')
    need(kind=='MMC' and re.fullmatch(r'mmcblk\d+',parent),'wrong internal parent')
    need(gpt.table_padding_zero,'unexpected nonzero reserved GPT storage')
    rows=parse_mountinfo(mountinfo); root=select_mount(rows,'/')
    need(root['root']=='/' and root['fstype']=='squashfs' and 'ro' in root['flags'],'running root must be read-only SquashFS')
    active=[r for r in records if r['dev']==root['dev']];need(len(active)==1,'root device is not a verified internal partition')
    p=verify_partition(gpt,active[0],parent)
    route=targets(gpt,compatible=compatible,kind=kind,parent=parent,running_root=p.id,cmdline=cmdline)
    mapped={}
    for key in ('active','inactive','boot','data'):
        matches=[r for r in records if r['number']==route[key+'_number']];need(len(matches)==1,'missing or duplicate internal partition device')
        rec=matches[0];part=verify_partition(gpt,rec,parent);need(part.id==route[key+'_uuid'],'internal route and GPT disagree');mapped[key]=rec
    all_devs={r['dev'] for r in records};need(len(all_devs)==len(records),'duplicate sysfs device number')
    actual=[r for r in rows if r['dev'] in all_devs]
    expected={'/':mapped['active']['dev']}
    if stage=='after':expected.update({'/boot':mapped['boot']['dev'],'/data':mapped['data']['dev']})
    # No Android, unrelated, duplicate or inactive-root mount is allowed.
    need(len(actual)==len(expected) and {r['mount']:r['dev'] for r in actual}==expected,'unexpected internal mount')
    for dest in ('/boot','/data'):
        seen=[r for r in rows if r['mount']==dest]
        if stage=='before':need(not seen,f'{dest} is already mounted')
        else:need(len(seen)==1,'duplicate mountpoint')
    if stage=='after':
        b=select_mount(rows,'/boot');d=select_mount(rows,'/data')
        need(b['root']=='/' and d['root']=='/' and b['fstype']=='vfat' and d['fstype']=='exfat','wrong internal filesystem')
        resolve(gpt,compatible=compatible,kind=kind,parent=parent,running_root=p.id,boot=mapped['boot']['id'],data=mapped['data']['id'],cmdline=cmdline,data_writable='rw' in d['flags'],boot_readonly='ro' in b['flags'],inactive_mounted=False)
    return dict(slot=route['slot'],disk='/dev/'+parent,boot='/dev/'+mapped['boot']['name'],data='/dev/'+mapped['data']['name'],root_uuid=p.id,boot_uuid=route['boot_uuid'],data_uuid=route['data_uuid'],inactive_uuid=route['inactive_uuid'],update_enabled=False)


def collect(stage):
    need(read_text('/etc/banana/board')=='duolite' and read_text('/etc/banana/internal-profile')==PROFILE,'not the dedicated internal candidate root')
    compat=Path('/sys/firmware/devicetree/base/compatible').read_bytes().rstrip(b'\0').decode().split('\0')
    need(COMPAT.issubset(compat),'wrong device')
    rows=Path('/proc/self/mountinfo').read_text(); root=select_mount(parse_mountinfo(rows),'/')
    link=(Path('/sys/dev/block')/root['dev']).resolve(strict=True); parent=link.parent.name
    need(re.fullmatch(r'mmcblk\d+',parent),'root is not on internal eMMC')
    s=Path('/sys/class/block'); disk=s/parent; kind=read_text(disk/'device/type')
    need(kind=='MMC' and read_text(disk/'removable')=='0' and read_text(disk/'queue/logical_block_size')=='512','wrong internal disk profile')
    path=Path('/dev')/parent; expect=path.lstat();need(stat.S_ISBLK(expect.st_mode),'not a block device')
    need(f'{os.major(expect.st_rdev)}:{os.minor(expect.st_rdev)}'==read_text(disk/'dev'),'internal disk identity mismatch')
    fd=os.open(path,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK|os.O_CLOEXEC)
    try:
        st=os.fstat(fd);need(stat.S_ISBLK(st.st_mode) and st.st_rdev==expect.st_rdev,'internal disk changed')
        gpt=read_gpt(fd,int(read_text(disk/'size')))
    finally:os.close(fd)
    records=[]
    for node in s.glob(parent+'p*'):
        if not (node/'partition').is_file():continue
        number=int(read_text(node/'partition')); name=node.name
        need(node.resolve(strict=True).parent.name==parent,'unexpected partition parent')
        e=dict(line.split('=',1) for line in (node/'uevent').read_text().splitlines() if '=' in line)
        # A root fixture has to agree by actual sysfs geometry and GPT UUID.
        dev=read_text(node/'dev');st=(Path('/dev')/name).lstat()
        need(stat.S_ISBLK(st.st_mode) and f'{os.major(st.st_rdev)}:{os.minor(st.st_rdev)}'==dev,'partition device identity changed')
        records.append(dict(number=number,name=name,parent=parent,dev=dev,start=int(read_text(node/'start')),size=int(read_text(node/'size')),id=e.get('PARTUUID',''),label=e.get('PARTNAME',''),holders=bool(list((node/'holders').iterdir()))))
    return validate(gpt,compatible=compat,kind=kind,parent=parent,cmdline=Path('/proc/cmdline').read_text(),records=records,mountinfo=rows,stage=stage)


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('stage',choices=('before','after'));p.add_argument('--shell-fields',action='store_true');a=p.parse_args()
    try:
        r=collect(a.stage)
        if a.shell_fields:print(r['slot'],r['disk'],r['boot'],r['data'])
        else:print(json.dumps(r,indent=2))
    except (OSError,ValueError,UnicodeError) as e:print('internal boot refused: '+str(e),file=sys.stderr);return 2
    return 0

if __name__=='__main__':sys.exit(main())
