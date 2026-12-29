#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Device-independent capacity choices for Duo Lite, READ-ONLY development UI.

No per-user disk IDs, fixed eMMC node names or userdata offsets; those are
resolved at runtime by the existing preflight. Does not initiate installation.
"""
from __future__ import annotations
import argparse
import json
import sys
from installer import GPT,Partition,GIB,SECTOR,ALIGN,BOOT,ROOT,MIN_DATA,MIN_ANDROID,align_down,plan,collect_live,boot_entries,need


def from_manifest(d):
    return GPT(d['sectors'],d['first'],d['last'],d['disk_id'],d['entries'],tuple(Partition(**p) for p in d['partitions']),d['table_padding_zero'])


def choices(g):
    userdata=[p for p in g.partitions if p.name=='userdata'];need(len(userdata)==1,'one userdata partition required');ud=userdata[0]
    limit=align_down(min(ud.end+1,g.last+1)); latest_end=limit-BOOT-2*ROOT-MIN_DATA
    maximum=(latest_end-ud.start)*SECTOR//GIB
    minimum=MIN_ANDROID*SECTOR//GIB
    need(maximum>=minimum,'not enough internal space')
    # Validate boundary choices using the same planner rather than silently
    # choosing a default Android allocation or bypassing GPT constraints.
    plan(g,minimum);plan(g,maximum)
    return dict(device_capacity_bytes=g.sectors*SECTOR,userdata_current_bytes=ud.sectors*SECTOR,
                android_min_gib=minimum,android_max_gib=maximum,minimum_linux_data_gib=MIN_DATA*SECTOR//GIB,
                candidate_sizes_gib=sorted({minimum,maximum}|{n for n in (16,24,32,48,64,96) if minimum<=n<=maximum}),
                minimum_is_not_ota_guarantee=True,needs_android_userdata_reset=True,live_write_available=False)


def portable_plan(g,android_gib):
    options=choices(g);need(options['android_min_gib']<=android_gib<=options['android_max_gib'],'Android capacity outside safe development range')
    target,_=plan(g,android_gib)
    return dict(mode='read-only-planned',write_supported=False,source_fingerprint=g.fingerprint(),capacity=options,layout=target.manifest(),staged_bls=boot_entries(target))


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--android-gib',type=int);p.add_argument('--interactive',action='store_true');a=p.parse_args()
    try:
        actual=collect_live();g=from_manifest(actual['layout']);options=choices(g)
        n=a.android_gib
        if a.interactive:
            need(n is None,'choose interactive or explicit size');print(json.dumps(options,indent=2),file=sys.stderr);n=int(input('Android에 남길 GiB (조회용, 설치하지 않음): '))
        print(json.dumps(options if n is None else portable_plan(g,n),indent=2,ensure_ascii=False));return 0
    except (OSError,ValueError,KeyError) as e:print('capacity preview refused:',e,file=sys.stderr);return 2

if __name__=='__main__':sys.exit(main())
