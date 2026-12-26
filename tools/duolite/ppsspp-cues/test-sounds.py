"""Offline tests using only matching local build inputs. Never launch emulators."""
import json,sys,tempfile,shutil
from pathlib import Path
from sounds import verify

root,source=map(Path,sys.argv[1:])
key=Path('usr/lib/banana/owner-gpu-test')
def refuse(root,stage):
    try:verify(root,source,stage)
    except ValueError:return
    raise AssertionError('accepted inconsistent manifest or bytes')
with tempfile.TemporaryDirectory() as name:
    scratch=Path(name)
    base=scratch/key
    (base/'ppsspp/assets').mkdir(parents=True)
    for name in ('ppsspp','armsx2'):
        file=key/(name+'-owner-manifest.json')
        shutil.copyfile(root/file,scratch/file)
    refuse(scratch,False)
    verify(scratch,source,True)
    refuse(scratch,True)
    cue=base/'ppsspp/assets/sfx_confirm.wav'
    original=cue.read_bytes()
    cue.write_bytes(original[:-2])
    refuse(scratch,False)
    cue.write_bytes(original)
    verify(scratch,source,False)
    manifest=base/'armsx2-owner-manifest.json'
    record=json.loads(manifest.read_bytes())
    record['depends_on_ppsspp_overlay_manifest_sha256']='0'*64
    manifest.write_text(json.dumps(record))
    refuse(scratch,False)
    print('PASS missing, duplicate stage, truncated cue and stale cross-manifest reference rejected')
