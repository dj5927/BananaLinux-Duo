"""Add pinned upstream UCM files to a private, disposable SM7750 build tree."""
import hashlib
import os
from pathlib import Path
import sys

def require(ok, msg):
    if not ok:
        raise ValueError(msg)

def checked(path, expected):
    data=path.read_bytes()
    require(hashlib.sha256(data).hexdigest()==expected, str(path))
    return data

def stage(root, source):
    root=root.resolve(strict=True)
    require(root!=Path('/'), 'use a disposable build directory')
    shared=root/'usr/share/banana/sm7750'
    checked(shared/'muted-alsa.conf','5318f0362c29de651d197bce839a47efb393cf06b29e2a837040898498ad7d58')
    require({p.name for p in (shared/'shared-profiles').iterdir()}==
            {'retroid-duo','retroid-duo-lite-plus'}, 'wrong profile set')
    ucm=root/'usr/share/alsa/ucm2'
    for f in ['lib/card-init.conf','lib/ctl-remap.conf','ucm.conf']:
        require((ucm/f).is_file(),f)
    name='ELIZA-RetroidPocket-I2S.conf'
    base=Path('RetroidPocket/ELIZA')
    link=Path('conf.d/eliza')/name
    target='../../'+str(base/name)
    donor=source/'system_files/usr/share/alsa/ucm2'
    require(os.readlink(donor/link)==target,'wrong upstream alias')
    files={
        ucm/base/name:checked(donor/base/name,'26caa7e6c9ba801c73f3fa959af0d11faba2a1e84441f46a9bdd60da6f016606'),
        ucm/base/'HiFi.conf':checked(donor/base/'HiFi.conf','4fa976a0dfa27870e7e81db181cf2ca0b1558d7235a6bbc5401e83c5dcdf2b61'),
        root/'usr/share/licenses/armada-eliza/LICENSE.md':checked(source/'LICENSE.md','334de5b799cb2aefec9d9da13bb8ceeb17fde1729d6d747db77f4b481b0e34b3')}
    for out in [*files,ucm/link]:
        require(out.parent.resolve()==out.parent and not os.path.lexists(out),str(out))
    for out,data in files.items():
        out.parent.mkdir(parents=True,exist_ok=True)
        with out.open('xb') as f:
            f.write(data)
        out.chmod(0o644)
    (ucm/link).parent.mkdir(parents=True,exist_ok=True)
    (ucm/link).symlink_to(target)
    require((ucm/link).samefile(ucm/base/name),'broken card alias')

if __name__=='__main__':
    stage(Path(sys.argv[1]),Path(sys.argv[2]))
