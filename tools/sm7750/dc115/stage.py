"""Stage a disposable private shared A root. Never modify a mounted card."""
import hashlib, shutil, sys
from pathlib import Path
root,lite,engine,ui,build=map(Path,sys.argv[1:])
here=Path(__file__).resolve().parent
def verify(p,pin):
    if hashlib.sha256(p.read_bytes()).hexdigest()!=pin: raise ValueError(p)
cfg=root/'etc/banana/systems.conf'
verify(cfg,'f78b4962504f178cc0438b638dc2835ff1dc54b4588a5bbf986be840d35e6b99')
verify(engine,'900b0a2c896be2e753f2642cb424ec57bc290ad701a0d29b1929e3213eba3dcd')
verify(ui,'f9574176a8d1277589bfddb9d81f29043563179eaca659a788901d0cb8aa2a2c')
runtime=root/'usr/lib/banana/sm7750-flycast-test'
runtime.mkdir()
lib=root/'usr/libexec/banana'
helpers=lib/'sm7750/dc'
helpers.mkdir()
for target,src,pin in (
    (runtime/'libzip.so.5',lite/'usr/lib/libzip.so.5','6aeaf5b320a5220ba3dd12a5bbd3ac492c39bb9be9e32e44a410649753a9ec6d'),
    (runtime/'libzstd.so.1',lite/'usr/lib/libzstd.so.1','764e0c129927531d6feadc277503abf95939d60b716c2dc3428e5986ab79e479'),
    (runtime/'libSDL2-2.0.so.0',runtime.parent/'sm7750-saturn-test/libSDL2-2.0.so.0','491dd4d781ca3d273adb580169165b49d67be43262c8ec3012ab5ba982a22684'),
    (helpers/'storage.py',lite/'usr/libexec/banana/flycast-owner-storage.py','22fb2a784223a82f21c7f49a7aeaef86837a46e4630e3b08a2d92c99d41015f7'),
    (helpers/'profile.py',lite/'usr/libexec/banana/lite_profile.py','8367f22564a275f785f7eeb51bd128713fe4a0cf000d5ab2a05559bba92005b2')):
    verify(src,pin)
    shutil.copy2(src,target)
shutil.copytree(lite/'usr/lib/banana/owner-easycast-test/licenses',runtime/'licenses')
for pkg in ('libzip-1.11.4','zstd-1.5.7'):
    shutil.copy2(build/pkg/'LICENSE',runtime/'licenses'/(pkg+'.txt'))
shutil.copy2(engine,runtime/'flycast')
launcher=lib/'run-flycast'
if launcher.exists() or launcher.is_symlink(): raise FileExistsError(launcher)
shutil.copyfile(here/'run-flycast',launcher)
launcher.chmod(0o755)
marker=root/'etc/banana/sm7750-flycast-owner-test'
marker.write_text('sm7750-flycast-owner-test-v1\n')
marker.chmod(0o644)
cfg.write_text(cfg.read_text()+"""
[dreamcast]
name = Dreamcast
maker = Sega
ext = chd gdi cdi cue
run = /usr/libexec/banana/run-flycast %ROM%
perf = performance
always = yes
""")
dest=root/'usr/bin/banana-ui'
dest.unlink()
shutil.copy2(ui,dest)
profile=helpers/'profile.py'
s=profile.read_text()
old="if Path('/etc/banana/board').read_text().strip() != 'duolite':"
assert s.count(old)==1
s=s.replace(old, """board = Path('/etc/banana/board').read_text().strip()
    if board not in ('retroid-duo','retroid-duo-lite-plus') or board != os.getenv('BANANA_BOARD'):""")
profile.write_text(s)
