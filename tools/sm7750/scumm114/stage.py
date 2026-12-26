"""Private Lab113 overlay + read-only Sat113 donor, never an installed system."""
from pathlib import Path
from hashlib import sha256
import shutil, sys
root,lite,ui=map(Path,sys.argv[1:])
here=Path(__file__).resolve().parent
def verify(path,digest):
    if path.is_symlink() or sha256(path.read_bytes()).hexdigest()!=digest:
        raise ValueError(path)
cfg=root/'etc/banana/systems.conf'
verify(cfg,'f8d32747c6271a695884569f89eb9f47bb3bb704ab107367bec848e60d2a02b8')
verify(root/'usr/lib/banana/sm7750-saturn-test/libSDL2-2.0.so.0','491dd4d781ca3d273adb580169165b49d67be43262c8ec3012ab5ba982a22684')
lib=Path('usr/libexec/banana')
files={
    Path('usr/bin/scummvm'):'90934848ddafb232ace234f9267c45d056a07fcd590b3ecba9594c8eca537efa',
    lib/'run-scummvm':'bc82880d08fcc656c8b39ccee2df73d8070802263c3cc1af9925dc3609412ae1',
    lib/'sa-settings-scummvm.py':'de6626758f71c8a5c175261c2945c1b0ceeeb8b27ab8fb461e78e7dbbfb1f6a6',
    lib/'psp_native_profile.py':'2e50afbf90169e7fafb4e94f4f00fd1abf0aae48aeef548762697336960451b2',
    lib/'sa_controller_profiles.py':'818dee80290b687332d8ada5190b27dd117019ec61de076f4fc90219f61e1a1c'}
for path,digest in files.items():
    verify(lite/path,digest)
    if (root/path).exists() or (root/path).is_symlink(): raise FileExistsError(path)
for path in files:
    shutil.copy2(lite/path,root/path)
for name in ('scummvm','licenses/banana-scummvm'):
    path=Path('usr/share')/name
    shutil.copytree(lite/path,root/path,symlinks=True)
launcher=root/lib/'run-scummvm'
s=launcher.read_text()
s=s[:s.index('entry=')]+(here/'owner.sh').read_text()+s[s.index('entry='):]
s=s[:s.index('export SDL_VIDEODRIVER')]+"""export SDL_VIDEODRIVER=offscreen SDL_BANANA_PANELS=top SDL_BANANA_TOP=DSI-1
export SDL_AUDIODRIVER=alsa BANANA_SCUMM_TOUCH_PANEL=1
export LD_LIBRARY_PATH=/usr/lib/banana/sm7750-saturn-test
"""+s[s.index('bin=${BANANA_SCUMMVM_BIN'):]
launcher.write_text(s)
cfg.write_text(cfg.read_text()+"""
[scummvm]
name = ScummVM
maker = ScummVM
folder = scummvm
ext = scummvm
run = /usr/libexec/banana/run-scummvm %ROM%
perf = balanced
aliases = scumm, scumm vm
""")
marker=root/'etc/banana/sm7750-scummvm-owner-test'
marker.write_text('sm7750-scummvm-owner-test-v1\n')
marker.chmod(0o644)
dest=root/'usr/bin/banana-ui'
dest.unlink()
shutil.copy2(ui,dest)
