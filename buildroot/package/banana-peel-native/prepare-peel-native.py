#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Prepare selected exact developer source edits, never download or stage binaries.
Only the verified source text is copied, not a buildable complete source archive.
"""
import argparse, hashlib, json, os
from pathlib import Path

PIN = {
 'platforms/duolite/duo-paths.h':'b25d5ad0aa4505aaa751abe3ab44b4355922f2f6871992c8a51262b61958b4a2',
 'test-device/run-peel':'73ddeb159fa74426296650014312ffbb4dfd315d5fb9239c232c4ffd04c7e182',
 'test-device/library.cpp':'9ff74db58f4e962e1bea18d4b57ec4d59378084bf2daa8baaf4680b4e188fd0d',
 'test-device/play.sh':'cfa793cac775317f0b7d88c4d8400712cee50b7c61bd2eb04d7e044084f0fec3',
 'platforms/duolite/frontend.sh':'fba8200d7d5927b033fe228fff8b0bf0f1e2c44a15a9d6e4baa16f33a6c4b418',
}
def checked(p):
    if any(x.is_symlink() for x in (*p.parents,p)) or not p.is_file():
        raise ValueError("Unexpected source file: "+str(p))
    return p

def replace(s, old, new):
    if s.count(old)!=1:
        raise ValueError("Exact source context changed: "+old[:65])
    return s.replace(old,new,1)

def changes(path, s):
    if path.endswith('/duo-paths.h'):
        return replace(s,'#define PEEL_APP_ROOT "/data/store/apps/peel-duolite"',
                         '#define PEEL_APP_ROOT "/usr/lib/banana/peel-duolite"')
    if path.endswith('/library.cpp'):
        # Optional user-provided lawful probe only; no broken entry if absent.
        return replace(s,'    items.push_back(inputTest(words));',
            '    if (fs::is_regular_file(fs::symlink_status("probe.3dsx",ec)))\n        items.push_back(inputTest(words));')
    if path.endswith('/run-peel'):
        for line in ('[ ! -d "$legacy/save" ] || PEEL_SAVE=$legacy/save',
                     '[ ! -d "$legacy/system" ] || PEEL_SYSTEM=$legacy/system',
                     '[ ! -d "$legacy/mesa" ] || MESA_SHADER_CACHE_DIR=$legacy/mesa',
                     '[ ! -f "$legacy/core-options.cfg" ] || PEEL_OPTS=$legacy/core-options.cfg'):
            s=replace(s,line+'\n','')
        s=replace(s,'    [ -z "$resolution" ] || add_override citra_resolution_factor "$resolution"',
            '    # The common in-game data root is mapped by the session launcher.\n'
            '    add_override citra_use_libretro_save_path "LibRetro Default"\n'
            '    add_override citra_use_virtual_sd enabled\n'
            '    [ -z "$resolution" ] || add_override citra_resolution_factor "$resolution"')
        s=replace(s,'                echo "Could not apply Peel settings to $PEEL_OPTS" >&2\n            fi\n        fi',
            '                echo "Could not apply Peel settings to $PEEL_OPTS" >&2\n                exit 1\n            fi\n        else\n            exit 1\n        fi')
        s=replace(s,'    (\n        [ "$system_gpu" = 0 ] && [ "$gpu_overlap" = 1 ]',
            '    (\n        if [ "$system_gpu" = 1 ]; then\n'
            '            case "$renderer" in opengl|vulkan) ;; *) exit 1 ;; esac\n'
            '            MESA_SHADER_CACHE_DIR=$state/mesa/$renderer\n'
            '            mkdir -p "$MESA_SHADER_CACHE_DIR" || exit 1\n'
            '            export MESA_SHADER_CACHE_DIR\n        fi\n'
            '        [ "$system_gpu" = 0 ] && [ "$gpu_overlap" = 1 ]')
        return s
    return s

def prepare(source, out):
    source=source.absolute();out=out.absolute()
    if os.path.lexists(out) or any(p.is_symlink() for p in out.parents):
        raise ValueError("Use a new non-symlink output")
    rows={}
    for path, expect in PIN.items():
        blob=checked(source/path).read_bytes()
        if hashlib.sha256(blob).hexdigest()!=expect or b'\0' in blob:
            raise ValueError("Unverified source: "+path)
        rows[path]=changes(path,blob.decode('utf-8')).encode('utf-8')
    out.mkdir(parents=True)
    for path,blob in rows.items():
        dest=out/path
        dest.parent.mkdir(parents=True,exist_ok=True);dest.write_bytes(blob)
    notice={'donor_commit':'bf680cd8da027f1c22a4ef82d251c5fc6c0ae0ad',
            'source_base':'5a3d09b866f3db5ff977f45cba433994964ba39c40b3e7e1dc040b5208bad4e7',
            'intent':'source-edits-only-not-buildable-not-runtime',
            'files':{p:{'donor_sha256':PIN[p],'modified_sha256':hashlib.sha256(b).hexdigest()} for p,b in rows.items()}}
    (out/'source-review.json').write_text(json.dumps(notice,indent=2)+'\n')

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('source',type=Path);p.add_argument('out',type=Path)
    a=p.parse_args();prepare(a.source,a.out)
