#!/usr/bin/env python3
"""Fail closed: only the precisely reviewed, source-only input set."""
import hashlib, json, pathlib, sys
if not __debug__: raise SystemExit("verification requires assertions enabled")
root=pathlib.Path(sys.argv[1]).resolve(strict=True)
manifest=json.loads((root/'SOURCE-MANIFEST.json').read_text())
assert manifest['schema']=='superdrastic-source-only-v1'
assert manifest['revision']=='38ddea84c8326b3ef298afa0307957fb971e5e39'
assert not any(manifest[k] for k in ('runtime_admitted','proprietary_engine_included','shader_assets_included','media_included'))
allowed={'LICENSE','THIRD_PARTY.md','VERSION','README.md','build.sh','docs/INTEGRATION.md'}
suffixes={'.c','.h','.S','.py','.md','.natvis','.modulemap'}
expected={}
for x in manifest['selected']:
    rel=x['path']; p=pathlib.PurePosixPath(rel)
    assert not p.is_absolute() and '..' not in p.parts and rel not in expected
    assert rel in allowed or (rel.startswith('src/') and (p.suffix in suffixes or p.name in ('LICENSE','VERSION'))),rel
    f=root/rel; assert f.is_file() and not f.is_symlink() and f.resolve()==f,rel
    b=f.read_bytes(); assert len(b)==x['bytes'] and hashlib.sha256(b).hexdigest()==x['sha256'],rel
    assert hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()==x['git_blob_sha1'],rel
    assert b'\0' not in b and not b.startswith((b'\x7fELF',b'MZ',b'RIFF',b'OggS',b'\x89PNG')),rel
    expected[rel]=x
# Buildroot has extraction/patch stamp files; permit only top-level .stamp_* files.
actual={}
for f in root.rglob('*'):
    assert not f.is_symlink(),str(f)
    if f.is_file():
        rel=f.relative_to(root).as_posix()
        if rel=='SOURCE-MANIFEST.json': continue
        if rel in {'.applied_patches_list','.stamp_downloaded','.stamp_extracted','.stamp_patched','.stamp_configured'}:
            assert f.stat().st_size==0, 'unexpected nonempty Buildroot metadata: '+rel
            continue
        actual[rel]=1
assert actual.keys()==expected.keys(), sorted(actual.keys()^expected.keys())
print('verified exact source-only SuperDrastic input',len(expected),'files; engine/shaders/media absent')
