#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Produce an internal-only test SquashFS from exact Beta 64, offline.

The source and destination are ordinary local files. The SquashFS pseudo-file
round trip preserves ownership, modes, symlinks and untouched byte streams.
No device writes, no publishable firmware or OTA package is produced.
Requires squashfs-tools 4.6.1+ on the development host.
"""
from __future__ import annotations
import argparse
import hashlib
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
from installer import canonical_file, need, open_file

HERE=Path(__file__).resolve().parent
ROOT_SHA='c68ab517d703578598f165bd96f112639359140291500f2a9501c98dffb6e6af'
RC_SHA='142ec8ea278a7ce774f666897e297be43941332fd694ef08e4f72a892182640b'
UPDATE_BOOT_SHA='0baa1cb8e30e3e1d5e409f6fbc81ee22320de68090bcf35155424952822c57d5'
BEGIN=b'slot=$(/usr/libexec/banana/duolite-sd-profile) || disk_fail '
END=b"mark 'data mounted'\n"
PROFILE=b'duolite-internal-boot-v1\n'
MARK=b'#\n# START OF DATA - DO NOT MODIFY\n#\n'
ROUTE=b'''# Dedicated internal candidate: no SD fallback, no firstboot or formatting.
INTERNAL=/usr/libexec/banana/internal-boot
route=$(/usr/bin/python3 -E -s -B "$INTERNAL/runtime_probe.py" before --shell-fields) || disk_fail 'Internal boot layout refused'
read -r slot DISK BOOT_PART DATA_PART extra <<EOF
$route
EOF
[ -z "$extra" ] || disk_fail 'Malformed internal route'
case "$slot" in a|b) ;; *) disk_fail 'Invalid internal slot' ;; esac
[ -b "$BOOT_PART" ] && [ -b "$DATA_PART" ] || disk_fail 'Required internal partition missing'
mount -t vfat -o ro,noatime "$BOOT_PART" /boot || disk_fail 'Could not mount internal boot read-only'
[ -s "/boot/loader/entries/banana-internal-$slot.conf" ] || disk_fail 'Internal BLS entry missing'
mount -t exfat -o noatime,uid=0,gid=0,fmask=0000,dmask=0000,iocharset=utf8,errors=remount-ro "$DATA_PART" /data || disk_fail 'Internal data not formatted or repaired'
/usr/bin/python3 -E -s -B "$INTERNAL/runtime_probe.py" after || disk_fail 'Internal mount identity mismatch'
mark "internal root disk $DISK"
printf '%s\\n' "$DISK" > /run/banana/disk
printf '%s\\n' "$slot" > /run/banana/slot
'''
STOP=b'''#!/bin/sh
# Deliberate internal-development isolation. No SD OTA or update writes.
echo 'Internal Duo Lite candidate: OTA not qualified; use the external SD for SD OTA' >&2
exit 1
'''


def sha(b):return hashlib.sha256(b).hexdigest()
def file_sha(p):
    with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()


def run(*argv,**kw):return subprocess.run([str(x) for x in argv],check=True,**kw)

def original_bytes(unsquash, root, path):return subprocess.check_output([str(unsquash),'-cat',str(root),path])


def patch_rc(source):
    need(sha(source)==RC_SHA,'rcS not exact Beta 64; do not patch guessed source')
    need(source.count(BEGIN)==1 and source.count(END)==1,'missing unique internal replacement boundaries')
    start=source.index(BEGIN);end=source.index(END,start)
    changed=source[:start]+ROUTE+source[end:]
    need(b'duolite-sd-profile' not in changed and b'/usr/libexec/banana/firstboot' not in changed,'SD-only path survived')
    return changed


def stage_changes(unsquash,root):
    rc=original_bytes(unsquash,root,'etc/init.d/rcS')
    need(sha(original_bytes(unsquash,root,'usr/libexec/banana/update-duolite-boot'))==UPDATE_BOOT_SHA,'updater foundation differs from exact Beta 64')
    need(original_bytes(unsquash,root,'etc/banana/board').strip()==b'duolite','wrong root board')
    need(original_bytes(unsquash,root,'etc/banana/version').strip()==b'0.8.0.42-beta64','wrong root version')
    need(original_bytes(unsquash,root,'etc/banana/update-family').strip()==b'duolite-rgds-v1','wrong original runtime family')
    changes={'etc/init.d/rcS':patch_rc(rc),'usr/libexec/banana/update':STOP,'usr/libexec/banana/update-duolite-rgds':STOP,'etc/banana/internal-profile':PROFILE}
    for n in ('installer.py','boot_profile.py','runtime_probe.py'):changes['usr/libexec/banana/internal-boot/'+n]=(HERE/n).read_bytes()
    return changes


def read_pseudo_header(path):
    with path.open('rb') as fd:
        lines=[]
        while True:
            line=fd.readline(65536);need(line.endswith(b'\n'),'unterminated or oversized pseudo header')
            if line==b'#\n':
                need(fd.read(len(MARK)-2)==MARK[2:],'unknown pseudo data boundary')
                return lines,fd.tell()
            need(len(lines)<100000,'oversized pseudo header');lines.append(line)


def pseudo_name(line):
    # Squashfs pseudo paths escape whitespace with backslashes and may contain
    # multiple tokens when displayed. Preserve the exact encoded name.
    escaped=False; quoted=False
    for n,ch in enumerate(line):
        if escaped:escaped=False;continue
        if ch==92:escaped=True;continue
        if ch==34:quoted=not quoted;continue
        if ch==32 and not quoted:return line[:n]
    raise ValueError('invalid pseudo path')


def edit_pseudo(original,output,changes):
    lines,offset=read_pseudo_header(original);data_size=original.stat().st_size-offset
    # All untouched pseudo records and the complete original data blob remain
    # byte-for-byte. New file bytes are appended, and only selected R records
    # point to the new offsets. Removing update-enabled never touches source.
    remaining=dict(changes);newlines=[];append=[];position=data_size;found=set();removed=False
    for line in lines:
        path=pseudo_name(line).decode('utf-8','strict')
        if path=='etc/banana/update-enabled':
            need(not removed and b' R ' in line,'unexpected update admission marker type');removed=True;continue
        if path not in remaining:
            # A hardlink pointing to a replaced script is not silently rewritten.
            if b' L ' in line:need(not any(line.rstrip().endswith(b' '+p.encode()) for p in changes),'hardlink references modified path')
            newlines.append(line);continue
        data=remaining.pop(path);fields=line.rstrip(b'\n').split(b' ')
        need(len(fields)==9 and fields[1]==b'R','expected a regular pseudo file for '+path)
        newlines.append(b' '.join(fields[:6]+[str(len(data)).encode(),str(position).encode(),b'0'])+b'\n')
        append.append(data);position+=len(data);found.add(path)
    required={'etc/init.d/rcS','usr/libexec/banana/update','usr/libexec/banana/update-duolite-rgds'}
    need(required<=found,'required source scripts absent')
    # Exact Beta 64 has no marker; still remove a regular marker in a fixture.
    # The wrapper scripts also refuse every SD OTA entry point.
    need(set(remaining)==set(changes)-required,'unexpected existing internal files')
    directory=b'usr/libexec/banana/internal-boot'
    need(not any(x.startswith(directory+b' ') for x in lines),'internal directory already exists')
    # The original rcS timestamp keeps the generated stage reproducible.
    stamp=next(x.split(b' ')[2] for x in lines if x.startswith(b'etc/init.d/rcS R '))
    newlines.append(directory+b' D '+stamp+b' 755 0 0\n')
    for name,data in sorted(remaining.items()):
        newlines.append(name.encode()+b' R '+stamp+b' 644 0 0 '+str(len(data)).encode()+b' '+str(position).encode()+b' 0\n')
        append.append(data);position+=len(data)
    with output.open('xb') as out,original.open('rb') as src:
        out.writelines(newlines);out.write(MARK);src.seek(offset);shutil.copyfileobj(src,out,1024*1024)
        for data in append:out.write(data)
    return {'removed':['etc/banana/update-enabled'] if removed else [],'changed':sorted(required),'added':sorted(remaining)}


def stage_root(input_file,output,tools):
    source=canonical_file(input_file);need(file_sha(source)==ROOT_SHA,'rootfs SHA differs from exact Beta 64 release');out=Path(output).absolute();need(out.parent.resolve(strict=True)==out.parent and not out.exists(),'new canonical output required')
    need(out.suffix=='.squashfs','candidate output must be a .squashfs regular file')
    u=tools/'unsquashfs';m=tools/'mksquashfs';changes=stage_changes(u,source)
    with tempfile.TemporaryDirectory(prefix='internal-root-stage-',dir=out.parent) as d:
        work=Path(d);orig=work/'original.pf';patched=work/'patched.pf';empty=work/'empty';empty.mkdir();candidate=work/'candidate.squashfs'
        run(u,'-pf',orig,source);counts=edit_pseudo(orig,patched,changes)
        root_line=next(x for x in read_pseudo_header(orig)[0] if x.startswith(b'/ D ')).split()
        need(len(root_line)==6,'unexpected root pseudo metadata')
        stamp,mode,uid,gid=(x.decode('ascii') for x in root_line[2:])
        run(m,empty,candidate,'-pf',patched,'-noappend','-comp','lz4','-b','131072','-processors','3','-no-progress',
            '-root-time',stamp,'-root-mode',mode,'-root-uid',uid,'-root-gid',gid,'-mkfs-time',stamp)
        need(candidate.stat().st_size<=1024**3,'candidate exceeds 1 GiB root partition')
        for name,data in changes.items():need(original_bytes(u,candidate,name)==data,'SquashFS readback failed: '+name)
        # Compare full pseudo metadata and hashes of every untouched data span.
        rb=work/'readback.pf';run(u,'-pf',rb,candidate)
        verify_untouched(orig,rb,changes)
        # New regular file, never overwrite. No link to a target disk.
        with out.open('xb') as dest,candidate.open('rb') as f:shutil.copyfileobj(f,dest,1024*1024)
        need(file_sha(out)==file_sha(candidate),'output SHA mismatch')
        return dict(mode='local_candidate_not_flashable',root_sha=file_sha(out),root_bytes=out.stat().st_size,**counts)


def pseudo_index(path):
    lines,data=read_pseudo_header(path);rows={}
    for line in lines:
        name=pseudo_name(line)
        need(name not in rows,'duplicate pseudo path');rows[name]=line.rstrip(b'\n')
    return rows,data


def verify_untouched(old,new,changes):
    a,ao=pseudo_index(old);b,bo=pseudo_index(new)
    changed={x.encode() for x in changes}|{b'etc/banana/update-enabled',b'usr/libexec/banana/internal-boot'}
    need(a.keys()-changed==b.keys()-changed,'unexpected pseudo inventory change')
    def digest(f,offset,size):
        f.seek(offset);h=hashlib.sha256()
        while size:
            buf=f.read(min(size,1024*1024));need(bool(buf),'short pseudo data');h.update(buf);size-=len(buf)
        return h.digest()
    with old.open('rb') as f,new.open('rb') as g:
        for path in a.keys()-changed:
            x,y=a[path],b[path]
            # Directories' timestamps/modes/ownership, symlinks, devices, and
            # hardlink references must match. Regular data offsets may differ.
            if b' R ' in x:
                s=x.rsplit(b' ',3);t=y.rsplit(b' ',3)
                need(s[0]==t[0] and s[1]==t[1] and s[3]==t[3],'regular metadata drift: '+str(path))
                need(digest(f,ao+int(s[2]),int(s[1]))==digest(g,bo+int(t[2]),int(t[1])),'file content drift: '+str(path))
            else:need(x==y,'metadata drift: '+str(path))
    need(b'etc/banana/update-enabled' not in b,'SD OTA marker survived')


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('root');p.add_argument('output');p.add_argument('--tools',type=Path,required=True);a=p.parse_args()
    try:print(stage_root(a.root,a.output,a.tools));return 0
    except (OSError,ValueError,subprocess.CalledProcessError) as e:print('root stage refused: '+str(e),file=sys.stderr);return 2

if __name__=='__main__':sys.exit(main())
