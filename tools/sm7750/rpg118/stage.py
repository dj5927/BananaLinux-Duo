"""Private Lab116 A overlay, mounted Lite Sat113, isolated engine, UI and Lite build root."""
from pathlib import Path
import hashlib, shutil, sys
root,lite,engine,ui,build=map(Path,sys.argv[1:])
here=Path(__file__).resolve().parent
def verify(path,digest):
    if hashlib.sha256(path.read_bytes()).hexdigest()!=digest: raise ValueError(path)
cfg=root/'etc/banana/systems.conf'
lib=Path('usr/libexec/banana')
session=root/lib/'sm7750/beta3-owner-test-session.py'
verify(cfg,'5006e7cb90a9e019ee5cf2596aebf0a55dc3893970b929fef1227e93f08aaf63')
verify(session,'68f2ee1efa818aff3fb885185c742e4529315fd511107460336ccb3e2a8d963d')
verify(ui,'dfc740ac10202632b344e7ec0f5e2a70acc622b760f29d3e45b5bd07d2499178')
verify(engine/'guard','c2a17afe9c5105d04ca6b2e777657308e3ff97c8b9a6b8e6b61c593af126de53')
verify(engine/'easyrpg-player','36bcfdaf2d51560b77eeb45f8a457aebe93bb8015a9b231b236def27c620a10a')
verify(lite/lib/'run-rpg','f6323bf2d89bd2cd3186726cd01924d96f168dba82f675f95f0eb5f7852890c4')
verify(lite/lib/'standalone_storage.py','ec4a72e62515c1c7f7ee8fa45acf5430918d62a036d2fb753a751e4b3416c14f')
runtime=root/'usr/lib/banana/sm7750-easyrpg'
runtime.mkdir()
libs=runtime/'easyrpg/lib'
libs.mkdir(parents=True)
for line in (here/'libs.sha256').read_text().splitlines():
    pin,name=line.split()
    src=lite/'usr/lib'/name
    verify(src,pin)
    shutil.copy2(src,libs/name)
sdl=runtime.parent/'sm7750-saturn-test/libSDL2-2.0.so.0'
verify(sdl,'491dd4d781ca3d273adb580169165b49d67be43262c8ec3012ab5ba982a22684')
shutil.copy2(sdl,libs/sdl.name)
shutil.copy2(engine/'guard',runtime/'guard')
shutil.copy2(engine/'easyrpg-player',libs.parent/'easyrpg-player')
licenses=runtime/'licenses'
shutil.copytree(lite/'usr/share/licenses/duolite-easyrpg',licenses)
for name in ('fluidsynth-2.4.7/LICENSE','fmt-12.1.0/LICENSE','harfbuzz-12.3.2/COPYING','icu-78.2/LICENSE','inih-62/LICENSE.txt','pixman-0.46.4/COPYING'):
    shutil.copy2(build/name,licenses/name.replace('/','-'))
launcher=root/lib/'run-easyrpg'
storage=root/lib/'standalone_storage.py'
if any(p.exists() or p.is_symlink() for p in (launcher,storage)): raise FileExistsError(lib)
shutil.copy2(lite/lib/storage.name,storage)
s=(lite/lib/'run-rpg').read_text()
s=s[s.index('D=${BANANA_RPG_DATA'):s.index('export BANANA_RPG_RGSS=')]
s=s[:s.index('if [ -n "${BANANA_RPG_RUNTIME')]+s[s.index('game=$(dirname'): ]
s=s[:s.index('export SDL_VIDEODRIVER')]+s[s.index('export HOME='):]
launcher.write_text((here/'owner.sh').read_text()+s)
launcher.chmod(0o755)
marker=root/'etc/banana/sm7750-easyrpg-owner-test'
marker.write_text('sm7750-easyrpg-owner-test-v1\n')
marker.chmod(0o644)
session.write_text(session.read_text().replace("for d in ('dreamcast','scummvm',","for d in ('easyrpg','dreamcast','scummvm',"))
cfg.write_text(cfg.read_text()+"""
[easyrpg]
name = EasyRPG
maker = RPG Maker 2000/2003
ext = zip easyrpg
run = /usr/libexec/banana/run-easyrpg %ROM%
perf = balanced
aliases = easyrpg, rpg2000, rpg2003
always = yes
""")
target=root/'usr/bin/banana-ui'
target.unlink()
shutil.copy2(ui,target)
