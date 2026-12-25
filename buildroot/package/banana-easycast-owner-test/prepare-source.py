#!/usr/bin/env python3
"""Recreate exact private source from the owner's pinned local GPL source archive.

No download. The selected text inventory is explicit; binary resources, game
media and firmware are not extracted. The temporary source EEPROM/art headers
are removed by the reviewed transform before any configure or compilation.
"""
import argparse,hashlib,json,pathlib,subprocess,sys,tarfile
HERE=pathlib.Path(__file__).resolve().parent
PIN='290194a5c07080b0c96b101b475ab784a2c816af8a51381142ad9b54fb2e24ee'
def sha(path):
    with path.open('rb') as stream:return hashlib.file_digest(stream,'sha256').hexdigest()
def tree_sha(root):
    h=hashlib.sha256();count=0
    for p in sorted(root.rglob('*')):
        if p.is_file():
            if p.is_symlink():raise ValueError('unexpected source symlink')
            h.update(p.relative_to(root).as_posix().encode()+b'\0'+sha(p).encode()+b'\0');count+=1
    return count,h.hexdigest()
def main():
    p=argparse.ArgumentParser();p.add_argument('archive',type=pathlib.Path);p.add_argument('scratch',type=pathlib.Path);p.add_argument('blank_vmu_header',type=pathlib.Path);a=p.parse_args()
    if sha(a.archive)!=PIN:raise ValueError('source archive pin mismatch')
    base=a.scratch.resolve();base.mkdir(parents=True,exist_ok=False);src=base/'selected-source';src.mkdir()
    rows=json.loads((HERE/'selected-source-inventory.json').read_text())
    expected={x['path']:(x['bytes'],x['sha256']) for x in rows};assert len(expected)==len(rows)
    for name,size,digest in json.loads((HERE/'supplemental-cmake-text.json').read_text()):
        assert name not in expected;expected[name]=(size,digest)
    seen=set()
    with tarfile.open(a.archive,'r:gz') as archive:
        for m in archive:
            rel=pathlib.PurePosixPath(m.name)
            if not rel.parts or rel.parts[0]!='source':continue
            name=pathlib.PurePosixPath(*rel.parts[1:]).as_posix()
            if name not in expected:continue
            size,digest=expected[name]
            if name in seen or not m.isfile() or '..' in rel.parts or m.size!=size:raise ValueError('invalid selected member '+name)
            # Exact reviewed source inventory also contains legacy-encoded
            # comments/notices. Preserve their bytes; reject NUL/binary data.
            raw=archive.extractfile(m).read()
            if b'\0' in raw or hashlib.sha256(raw).hexdigest()!=digest:raise ValueError('selected source hash '+name)
            dst=src/name;dst.parent.mkdir(parents=True,exist_ok=True);dst.write_bytes(raw);seen.add(name)
    if seen!=set(expected):raise ValueError('selected source missing')
    subprocess.run([sys.executable,str(HERE/'prepare-first.py'),str(base),str(a.blank_vmu_header)],check=True)
    subprocess.run([sys.executable,str(HERE/'prepare-second.py'),str(base)],check=True)
    for n in ('first','second'):
        name='private-transforms-'+n+'.json'
        if json.loads((base/name).read_text())!=json.loads((HERE/name).read_text()):raise ValueError('transform mismatch '+n)
    for n in ('third','fourth'):
        subprocess.run(['patch','-p1','--fuzz=0','-i',str(HERE/('private-transforms-'+n+'.patch'))],cwd=src,check=True)
    for banned in ('core/hw/naomi/naomi_roms_eeprom.h','core/ui/duo_art.h'):
        assert not (src/banned).exists(),banned
    count,digest=tree_sha(src);print('prepared selected source',count,digest)
if __name__=='__main__':main()
