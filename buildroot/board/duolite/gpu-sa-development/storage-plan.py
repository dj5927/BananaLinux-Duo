#!/usr/bin/env python3
"""Read-only PSP/PS2 storage path plan. No launch, migration, card creation or save writes."""
import json, os, sys
from pathlib import Path
MARK='duolite-gpu-sa-development-no-runtime-v1'
PSP_LEGACY=(
 'banana/easyemu/userdata/psp-2.0-trial/config/ppsspp/PSP/SAVEDATA',
 'banana/easyemu/userdata/psp/config/ppsspp/PSP/SAVEDATA',
 'bios/psp/PSP/SAVEDATA',
 'saves/psp/PSP/SAVEDATA',
)
def need(ok,msg):
    if not ok:raise ValueError(msg)
def clean_parent(root,rel):
    p=root
    for part in Path(rel).parts:
        p=p/part
        if os.path.lexists(p):
            need(p.is_dir() and not p.is_symlink() and p.resolve(strict=True)==p,'unexpected storage link/non-directory '+rel)
    return p
def plan(data,board,marker):
    data=Path(data)
    need(board=='duolite','only exact Lite development profile; SM model/runtime not admitted')
    need(data.is_absolute() and data.is_dir() and data.resolve(strict=True)==data,'noncanonical media root')
    need(Path(marker).is_file() and not Path(marker).is_symlink() and Path(marker).read_text()==MARK+'\n','development marker missing')
    canonical=clean_parent(data,'saves/psp/SAVEDATA')
    ps2=clean_parent(data,'saves/ps2/memcards')
    paths={
      'psp_roms':clean_parent(data,'roms/psp'),
      'ps2_roms':clean_parent(data,'roms/ps2'),
      'psp_raw_savedata':canonical,
      'psp_states':clean_parent(data,'states/psp/ppsspp-2.0.2'),
      'ps2_raw_memcards':ps2,
      'ps2_states':clean_parent(data,'states/ps2/armsx2-28dba607'),
      'ps2_user_bios':clean_parent(data,'bios/ps2'),
    }
    conflicts=[]
    for rel in PSP_LEGACY:
        p=data/rel
        if not os.path.lexists(p):continue
        # The old bios shortcut may legitimately alias the same directory.
        if p.exists() and canonical.exists() and os.path.samefile(p,canonical):continue
        if p.is_symlink() or not p.is_dir() or any(p.iterdir()):conflicts.append(rel)
    return {'scope':'storage path plan only, no runtime or save migration','board':board,
            'runtime_admitted':False,'full_card_drm_admitted':False,
            'psp_legacy_requires_review':conflicts,'ps2_card_format_conversion_admitted':False,
            'lsfg_dll_bundled':False,'paths':{k:v.relative_to(data).as_posix() for k,v in paths.items()}}
if __name__=='__main__':
    try:
        if len(sys.argv)!=4:raise ValueError('usage: storage-plan.py DATA BOARD INERT_MARKER')
        print(json.dumps(plan(*sys.argv[1:]),sort_keys=True))
    except (OSError,ValueError) as e:raise SystemExit(str(e))
