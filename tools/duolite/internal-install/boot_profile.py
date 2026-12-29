#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Internal A/B routing contract, deliberately not installed as rcS or OTA hook.

Pure validation for offline tests. Hardware adaptation must establish the facts
using live sysfs, verified GPT and mountinfo, not through user-editable flags.
"""
from installer import LABELS, BOOT, ROOT, MIN_DATA, COMPAT, ESP, LINUX, BASIC, need


def targets(gpt, *, compatible, kind, parent, running_root, cmdline):
    need(COMPAT.issubset(compatible) and not any('plus' in x.lower() for x in compatible), 'wrong board')
    need(kind=='MMC' and parent not in ('','SD'), 'wrong storage parent')
    slots={}
    for name in LABELS:
        matches=[p for p in gpt.partitions if p.name==name]
        need(len(matches)==1, 'internal layout has missing or duplicate '+name)
        slots[name]=matches[0]
    b,a,c,d=(slots[n] for n in LABELS)
    need((b.type,a.type,c.type,d.type)==(ESP,LINUX,LINUX,BASIC),'internal GPT partition types mismatch')
    need((b.sectors,a.sectors,c.sectors)==(BOOT,ROOT,ROOT) and d.sectors>=MIN_DATA,'internal partition sizes mismatch')
    need(b.end+1==a.start and a.end+1==c.start and c.end+1==d.start,'internal partitions not contiguous')
    need([b.number+1,b.number+2,b.number+3]==[a.number,c.number,d.number],'internal partition numbers wrong')
    ud=[p for p in gpt.partitions if p.name=='userdata'];need(len(ud)==1 and ud[0].end+1==b.start and ud[0].number+1==b.number,'internal layout not after userdata')
    need(all(p.end < b.start or p in (b,a,c,d) for p in gpt.partitions),'unexpected internal trailing partition')
    tokens=[x for x in cmdline.split() if x.startswith('root=')]
    need(len(tokens)==1 and tokens[0].startswith('root=PARTUUID='),'exact PARTUUID root required')
    root=tokens[0].split('=',2)[2].lower()
    need(root==running_root.lower() and root in (a.id,c.id),'running root is not an internal Banana root')
    slot='a' if root==a.id else 'b'
    active,inactive=(a,c) if slot=='a' else (c,a)
    # This function constructs NO writes. The separate production OTA backend
    # would have to re-read this topology under a lock before any transaction.
    return dict(slot=slot,active_uuid=active.id,inactive_uuid=inactive.id,
                boot_uuid=b.id,data_uuid=d.id,active_number=active.number,
                inactive_number=inactive.number,boot_number=b.number,data_number=d.number,
                storage_parent=parent,update_enabled=False)


def resolve(gpt, *, compatible, kind, parent, running_root, boot, data,
            cmdline, data_writable, boot_readonly, inactive_mounted):
    route=targets(gpt,compatible=compatible,kind=kind,parent=parent,running_root=running_root,cmdline=cmdline)
    need(boot.lower()==route['boot_uuid'] and data.lower()==route['data_uuid'],'boot/data UUIDs must be from the same internal parent')
    need(boot_readonly and data_writable and not inactive_mounted,'mount state unsafe for A/B update')
    return route
