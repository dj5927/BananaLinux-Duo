"""Prepare a disposable private overlay. Never operate on a running root."""
import hashlib
from pathlib import Path
import shutil
import sys

lite, runtime, out = map(Path, sys.argv[1:])
def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

src = lite/'usr/libexec/banana'
template = src/'pirry-owner-test-supervisor.py'
if sha(template) != '48699cbe86a4e5e72eb8d5d1374b575de04ebd7cf45753294b594bdcf1e8e5c7':
    raise SystemExit("expected Pad59 supervisor")
out.mkdir()
dest = out/'usr/libexec/banana/sm7750/pirry'
dest.mkdir(parents=True)
for name in ('sa_quick.py','saturn-supervisor.py','sa_controller_profiles.py','psp_native_profile.py'):
    shutil.copyfile(src/name,dest/name)
fonts = Path('usr/share/banana/pirry/fonts')
(out/fonts).mkdir(parents=True)
for name in ('Roboto-Regular.ttf','Roboto-Bold.ttf','entypo.ttf'):
    shutil.copyfile(lite/fonts/name,out/fonts/name)
payload = out/'usr/lib/banana/sm7750-saturn-test'
payload.mkdir(parents=True)
s=template.read_text()
for name,old in [('yabasanshiro','83e87f7facbc8007f0912bd6d7b55bef666b15019ba25165658896429bfedc31'),
                 ('libSDL2-2.0.so.0','971036863dfa151bcd610022b2a4f8ef7a104f8245d5d9f751fc70e97f811efd')]:
    f=runtime/name
    if not f.is_file() or f.is_symlink() or sha(f)==old or f.stat().st_size>4194304:
        raise SystemExit(f"invalid SM runtime {name}")
    shutil.copyfile(f,payload/name)
    (payload/name).chmod(0o755 if name=='yabasanshiro' else 0o644)
    s=s.replace(old,sha(f))
s=s.replace('owner-saturn-test','sm7750-saturn-test').replace('duolite-pirry','sm7750-pirry')
s=s.replace('BANANA_LITE_HALF','BANANA_SM7750_HALF').replace('BANANA_SATURN_LITE_NATIVE','BANANA_SATURN_SM7750_NATIVE')
def section(start,end,new):
    global s
    a=s.index(start)
    b=s.index(end,a)
    s=s[:a]+new+s[b:]
section('    for name,expected in','    for denied in','''    model=os.environ.get("BANANA_BOARD")
    require(model in ("retroid-duo","retroid-duo-lite-plus") and
            os.environ.get("BANANA_SM7750_SA_TOP_LEASE")==model and
            os.environ.get("BANANA_SYSTEM")=="saturn","invalid SM session")
    require(immutable_file(Path("/etc/banana/board"))==(model+"\\n").encode(),"wrong board")
    require(immutable_file(Path("/etc/banana/sm7750-pirry-owner-test"))==(OWNER_SESSION+"\\n").encode(),"wrong marker")
''')
section('    pad.set("deviceName"', '    root.write(path', '''    guid,sep,name=identity.rstrip("\\n").partition("\\t")
    require(sep and re.fullmatch("[0-9a-f]{32}",guid) and guid!="0"*32 and
            0<len(name)<=128 and name.isprintable(),"invalid gamepad identity")
    pad.set("deviceName",name)
    pad.set("deviceGUID",guid)
''')
s=s.replace('def set_inputs(run):','def set_inputs(run,identity):').replace('set_inputs(work)','set_inputs(work,identity)')
section('    require(os.environ.get("BANANA_TOP")','    lease_text=', '''    require(os.environ.get("BANANA_TOP")=="DSI-1" and os.environ.get("BANANA_BOTTOM")=="DSI-2" and
            os.environ.get("BANANA_TOP_ROTATION")=="270","invalid display identity")
''')
section('        probe_env["BANANAFRONT_', '        # Immutable files', '''        probe_env.update(SDL_VIDEODRIVER="offscreen",SDL_BANANA_PANELS="top",SDL_BANANA_TOP="DSI-1",
                         BANANA_SATURN_OWNER_TEST="1",BANANA_SATURN_SM7750_NATIVE="1",LD_LIBRARY_PATH=str(RUNTIME))
        identity=subprocess.run([str(RUNTIME/"yabasanshiro"),"--sm7750-display-probe"],env=probe_env,
                                pass_fds=(lease,),timeout=10,check=True,capture_output=True,text=True).stdout
''')
s=s.replace('            env.pop("BANANA_SM7750_HALF",None)','''            for k in ("BANANA_SM7750_HALF","BANANA_SATURN_LITE_NATIVE","SDL_GAMECONTROLLERCONFIG_FILE"):
                env.pop(k,None)''')
s=s.replace('("banana","owner-sa-test","pirry")','("banana","sm7750-sa-test","pirry")')
# ALSA null drains without waiting. Only the private muted session needs
# SDL's timed sink. Keep the physical and PipeWire clients on ALSA.
old='SDL_AUDIODRIVER="alsa",BANANA_SATURN_OWNER_TEST='
if s.count(old)!=1:
    raise SystemExit("unexpected SM7750 audio selection")
driver='("dummy" if env.get("ALSA_CONFIG_PATH")=="/usr/share/banana/sm7750/muted-alsa.conf" else "alsa")'
s=s.replace(old,'SDL_AUDIODRIVER='+driver+',BANANA_SATURN_OWNER_TEST=')
compile(s,'supervisor.py','exec')
(dest/'supervisor.py').write_text(s)
# Keep the opt-in marker outside the overlay. Staging alone must not enable launch.
