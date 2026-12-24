#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Reconstruct exact source-only, non-runtime Peel stage from pinned inputs.
All selected text must match positive manifests. Never unpack whole archives.
"""
from pathlib import Path, PurePosixPath
import argparse, hashlib, json, os, shutil, subprocess, sys, tarfile, zipfile
PKG=Path(__file__).resolve().parent
PIN={
 'Peel-3DS-v0.2.10-source.tar.gz':'5a3d09b866f3db5ff977f45cba433994964ba39c40b3e7e1dc040b5208bad4e7',
 'Peel-DuoLite-Alpha-02-02.zip':'3eeb87a028b4bd6b3575c3f09206a08f104ebacea450e2186afe4827eac42a32',
 'kms.cpp':'9c31201fc77e9e357fb1c705c4a58d7ccc531a1200d439196ffd335093a23051',
 'kms.h':'54c6112fabaa7244b2e804c4dcfdc0ee950703374b7b90e04107e2d3174729d8',
 'scanout.h':'39397414bbbb1981f7d2188f5e6fd0b80a92a4a92857e06527dd595955445d89',
 'plane-selection.h':'2017411c3c6d16009bd47220ae7b8723c20ebeab67048268172f7c3fa754f3b9',
 'touch_geometry.h':'c8ad970370a31a7935d0d345770250bb6b4e0bf7b050b361a63f7b21b2d186e4',
 'LICENSE':'48ad28a2cef4b65c06a68b318eb22f17affd8b186e0a43218b4f69dc88f38e9c',
 '0001-duo-lite.patch':'c974d3706031cff929ccc0ce8b602d3acfce43dcc2f86ea164b3d5299ab1075b',
}
def sha(b):return hashlib.sha256(b).hexdigest()
def validate_file(path,want):
    # Download directory may be a Buildroot cache symlink, but the actual
    # file must be regular and hash-verified before use.
    if not path.is_file() or hashlib.file_digest(path.open('rb'),'sha256').hexdigest()!=want:
        raise ValueError('Wrong pinned input '+path.name)

def manifest(path):
    rows={}
    for line in path.read_text().splitlines():
        h,size,name=line.split('\t')
        safe=PurePosixPath(name)
        if safe.is_absolute() or '..' in safe.parts or name in rows:
            raise ValueError('Unsafe manifest entry')
        rows[name]=(h,int(size))
    return rows

def extract_selected(archive,manifest_path,dest,prefix=''):
    rows=manifest(manifest_path);seen=set()
    dest.mkdir()
    with tarfile.open(archive,'r:gz') as t:
        for m in t:
            name=m.name.removeprefix('./')
            if prefix:
                if not name.startswith(prefix):continue
                name=name[len(prefix):]
            if name not in rows:continue
            if not m.isfile() or name in seen:raise ValueError('Unexpected duplicate/type')
            b=t.extractfile(m).read()
            if (sha(b),len(b))!=rows[name] or b'\0' in b:
                raise ValueError('Selected source hash mismatch '+name)
            b.decode('utf8')
            f=dest/name;f.parent.mkdir(parents=True,exist_ok=True);f.write_bytes(b)
            if m.mode&0o111:f.chmod(0o755)
            seen.add(name)
    if seen!=set(rows):raise ValueError('Missing selected source entries')

def patch(root,path):
    subprocess.run(['patch','--batch','--forward','--fuzz=0','-p1','-i',str(path.resolve())],cwd=root,check=True)

def guard(path,needle,label):
    s=path.read_text()
    if s.count(needle)!=1:raise ValueError('Unexpected entrypoint '+str(path))
    # Volatile, internally inaccessible guard keeps real code linked rather
    # than optimizing all runtime references away from the compile witness.
    t=needle+'\n    static volatile int banana_compile_only = 1;\n    if (banana_compile_only) { '+label+' }'
    path.write_text(s.replace(needle,t,1))

def main():
    a=argparse.ArgumentParser(description=__doc__)
    a.add_argument('download_dir',type=Path);a.add_argument('out',type=Path)
    args=a.parse_args();dl=args.download_dir.resolve(strict=True);out=args.out.resolve(strict=True)
    for filename,h in PIN.items(): validate_file(dl/filename,h)
    work=out/'source-proof';work.mkdir()
    # Immutable source inputs are referenced only for the extraction phase.
    base=dl/'Peel-3DS-v0.2.10-source.tar.gz'
    (work/'official-base-source.tar.gz').symlink_to(base)
    with zipfile.ZipFile(dl/'Peel-DuoLite-Alpha-02-02.zip') as z:
        entries=[x for x in z.infolist() if x.filename=='Peel-DuoLite-Alpha-02-source.tar.gz']
        if len(entries)!=1 or entries[0].file_size!=4863551:raise ValueError('Donor source member changed')
        b=z.read(entries[0])
        if sha(b)!='dd9efe3e2fcd6b2aa554317e571d407fedba1e88ee6a824bcda5ea2bc008ac9b':raise ValueError('Wrong donor source digest')
        donor=work/'official-donor-source.tar.gz';donor.write_bytes(b)
    extract_selected(donor,PKG/'donor-allow.tsv',work/'donor-approved-text','Peel-DuoLite-Alpha-02-source/')
    extract_selected(base,PKG/'frontend-base-allow.tsv',work/'frontend-base')
    env=dict(os.environ,PYTHONDONTWRITEBYTECODE='1',LC_ALL='C.UTF-8')
    for name in ('prove-core-patches.py','stage-core-compile-source.py'):
        subprocess.run([sys.executable,'-B',str(PKG/name)],cwd=work,env=env,check=True)
    source=work/'core-compile-source'
    for variant in ('opengl','vulkan'):
        target=out/variant;shutil.move(source/variant,target)
        patch(target,PKG/'gpu-gs-adreno-storage-order.diff')
        guard(target/'src/citra_libretro/citra_libretro.cpp',
              'bool retro_load_game(const struct retro_game_info* info) {',
              '(void)info; return false;')
    shutil.copyfile(work/'frontend-base/r22/rt11-build-command.json',out/'rt11-build-command.json')
    donorroot=work/'donor-approved-text'
    subprocess.run([sys.executable,'-B',str(PKG/'prepare-peel-native.py'),str(donorroot),str(work/'modified-text')],env=env,check=True)
    patch(work/'modified-text',PKG/'launcher-gs-opt-in.diff')
    patch(donorroot,PKG/'menu-identity-and-phase.diff')
    for name in ['platforms/duolite/duo-paths.h','test-device/run-peel','test-device/library.cpp']:
        shutil.copyfile(work/'modified-text'/name,donorroot/name)
    f=out/'frontend';f.mkdir()
    shutil.copytree(donorroot/'test-device',f/'standalone')
    shutil.copytree(donorroot/'platforms/duolite',f/'profile')
    shutil.copytree(work/'frontend-base/banana/ui',f/'banana/ui')
    shutil.copytree(work/'frontend-base/zest',f/'zest')
    shutil.copytree(work/'frontend-base/mesa',f/'mesa')
    ui=f/'banana/ui/src'
    for name in ('kms.cpp','kms.h','scanout.h','plane-selection.h','touch_geometry.h'):shutil.copyfile(dl/name,ui/name)
    lines=(dl/'0001-duo-lite.patch').read_text().splitlines(True);active=False;result=[]
    for line in lines:
        if line.startswith('diff --git '):active=line.split()[2].startswith('a/ui/src/kms.')
        if active:result.append(line)
    filtered=''.join(result).encode()
    if sha(filtered)!='c32f125e4e51503323c1df569ed26303e48c1e9b9914ba26f9fad3476f773027':raise ValueError('Wrong filtered KMS patch')
    filt=work/'display.patch';filt.write_bytes(filtered)
    patch(f/'banana',filt)
    inp=ui/'input.cpp';inp.write_text(inp.read_text())
    patch(ui,f/'standalone/play-card/stick-input.patch')
    patch(ui,f/'profile/library-panel.patch')
    for name in ('state','play-card','include','lcd','front'):(f/name).symlink_to(Path('standalone')/name)
    (f/'core').symlink_to('../opengl')
    (f/'build/zest').mkdir(parents=True)
    for src in (f/'zest/light').glob('*.comp'):(f/'build/zest'/(src.stem+'.inc')).write_text(json.dumps(src.read_text())+'\n')
    guard(f/'standalone/library.cpp','int main(int argc, char** argv) try {','return 78;')
    guard(f/'standalone/front/peel.c','int main(int argc, char **argv) {','return 78;')
    guard(f/'standalone/r25.2/cia/peel-cia.c','int main(int argc, char** argv) {','return 78;')
    notices=out/'notices';notices.mkdir()
    for p in ('LICENSE','THIRD_PARTY.md','test-device/vendor/THIRD-PARTY-NOTICES.txt','test-device/vulkan/driver/licenses/GPL-2.0.txt'):
        shutil.copyfile(donorroot/p,notices/Path(p).name)
    shutil.copyfile(dl/'LICENSE',notices/'Duo-Lite-display-LICENSE')
    # Preserve exact proof and source selection inventory, no binary archive copy.
    shutil.copyfile(work/'core-patch-proof-v4/receipt.json',out/'donor-tree-proof.json')
    shutil.copyfile(source/'inventory.json',out/'source-selection.json')
    shutil.rmtree(work)
    print('PASS exact source-only reconstruction; compile-only load/entry guards, no runtime installation')
if __name__=='__main__':main()
