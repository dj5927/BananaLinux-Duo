"""Integrate reviewed PS68/69 products on a disposable Lab67 copy."""
import hashlib,json,os,shutil,sys,tempfile
from pathlib import Path
root,lite,products,ui=map(lambda x:Path(x).resolve(),sys.argv[1:])
lib=root/'usr/lib/banana'
src=lite/'usr/libexec/banana'
tools=root/'usr/libexec/banana'
marker=root/'etc/banana/sm7750-ps2-owner-test'
base=lib/'sm7750-ps2-test'
offline=lib/'offline-abi'
def put(p,data,mode=0o644):
    if p.is_symlink() or p.resolve()!=p or not p.is_relative_to(root):raise ValueError(p)
    with tempfile.NamedTemporaryFile(dir=p.parent,delete=False) as f:f.write(data)
    os.chmod(f.name,mode)
    os.replace(f.name,p)
if root==Path('/') or (root/'etc/banana/update-enabled').exists() or marker.exists() or (tools/'run-ps2').exists():
    raise ValueError('expected private Lab67 copy')
def copy(p,q,mode=0o644):
    if not p.is_file() or p.is_symlink(): raise ValueError(p)
    put(q,p.read_bytes(),mode)
s=(src/'run-owner-armsx2').read_text()
if hashlib.sha256(s.encode()).hexdigest()!='c398b8705a188d6f000b842af84a98332a16789e64f8dfc2c75b52d3cf490e4c':raise ValueError('unexpected Lite launcher')
a=s.index('    need(exact(Path("/etc/banana/board")')
b=s.index('    need(all(os.environ',a)
s=s[:a]+'''    need(os.getuid()==os.geteuid()==os.getgid()==os.getegid()==1000,"wrong session user")
    board=subprocess.check_output(["/usr/bin/python3","-I","-B","-S","/usr/libexec/banana/sm7750/shared-owner-runtime.py"],text=True,timeout=4).strip()
    need(board in ("retroid-duo","retroid-duo-lite-plus"),"invalid shared board")
    need(exact(Path("/etc/banana/sm7750-ps2-owner-test"),b"sm7750-ps2-owner-test-v1\\n"),"missing PS2 marker")
    e={"BANANA_BOARD":board,"BANANA_SM7750_SA_TOP_LEASE":board,"BANANA_SYSTEM":"ps2",
       "BANANA_PS2_OWNER_TEST_SESSION":"sm7750-ps2-owner-test-v1","BANANA_TOP":"DSI-1","BANANA_BOTTOM":"DSI-2",
       "BANANA_TOP_ROTATION":"270","BANANA_RA_CMD":str(FIFO),"BANANA_EASY_STATUS_FILE":"/run/banana/mkxp-status-"+str(os.getpid())}
'''+s[b:]
s=s.replace('owner-gpu-test','sm7750-sa-test').replace('usr/lib/banana/sm7750-sa-test','usr/lib/banana/sm7750-ps2-test')
s=s.replace('duolite-owner-armsx2-headless-v1','sm7750-owner-armsx2-headless-v1').replace('ppsspp/assets/','fonts/')
s=s.replace('cortex-a73','cortex-a53').replace('exact Lite','exact SM7750')
a=s.index(',SDL_GAMECONTROLLERCONFIG_FILE=')
b=s.index('            status=Path',a)
s=s[:a]+''')
            pe=dict(common,LD_LIBRARY_PATH=str(R/"presenter"),BANANA_SM7750_PS2_PRESENT="sm7750-ps2-v1",
                    BANANA_DRM_LEASE_FD=str(lease),SDL_VIDEODRIVER="dummy",SDL_BANANA_PANELS="top",SDL_BANANA_TOP="DSI-1")
            audio="dummy" if common.get("ALSA_CONFIG_PATH")=="/usr/share/banana/sm7750/muted-alsa.conf" else "alsa"
            ee=dict(common,BANANA_OWNER_ARMSX2_STATE_DIR=str(state_dir),BANANA_OWNER_ARMSX2_HEADLESS="sm7750-headless-v1",
                    SDL_VIDEO_DRIVER="dummy",SDL_VIDEODRIVER="dummy",SDL_AUDIO_DRIVER=audio,SDL_AUDIODRIVER=audio,VK_DRIVER_FILES=str(icd))
'''+s[b:]
s=s.replace('upper GLES','upper SDL2').replace('except (ValueError,OSError,RuntimeError','except (subprocess.SubprocessError,ValueError,OSError,RuntimeError')
compile(s,'supervisor.py','exec')
dest=tools/'sm7750/ps2'
dest.mkdir()
put(dest/'supervisor.py',s.encode())
for name in ('armsx2_owner_profile.py','lite_profile.py'):
    put(dest/name,(src/name).read_bytes().replace(b'owner-gpu-test',b'sm7750-sa-test'))
base.mkdir()
for d in ('armsx2','presenter','fonts'):(base/d).mkdir()
copy(products/'armsx2-sdl',base/'armsx2/armsx2-sdl',0o755)
copy(products/'presenter/presenter',base/'armsx2/armsx2-presenter',0o755)
copy(products/'presenter/libSDL2-2.0.so.0',base/'presenter/libSDL2-2.0.so.0')
font='Roboto_Condensed-Regular.ttf'
copy(offline/'PPSSPPSDL/assets'/font,base/'fonts'/font)
arm=offline/'armsx2-sdl'
for f in arm.glob('lib*.so.*'):copy(f,base/f.name)
for f in (arm/'resources').rglob('*'):
    q=base/'armsx2'/f.relative_to(arm)
    if f.is_dir():q.mkdir(exist_ok=True,parents=True)
    else:copy(f,q)
files=[dict(path=str(p.relative_to(base)),bytes=p.stat().st_size,sha256=hashlib.sha256(p.read_bytes()).hexdigest()) for p in sorted(base.rglob('*')) if p.is_file()]
put(base/'armsx2-owner-manifest.json',json.dumps(dict(scope="sm7750-owner-armsx2-headless-v1",files=files)).encode())
put(tools/'run-ps2',b'#!/bin/sh\nset -eu\nunset LD_PRELOAD LD_LIBRARY_PATH LD_AUDIT PYTHONPATH PYTHONHOME\nexec /usr/bin/python3 -E -s -B /usr/libexec/banana/sm7750/ps2/supervisor.py "$@"\n',0o755)
reg=root/'etc/banana/systems.conf'
session=tools/'sm7750/beta3-owner-test-session.py'
if '[ps2]' in reg.read_text() or session.read_text().count('"psx","saturn"')!=1:raise ValueError('unexpected registry')
put(session,session.read_bytes().replace(b'"psx","saturn"',b'"ps2","psx","saturn"'),session.stat().st_mode&0o777)
put(reg,reg.read_bytes()+b'\n[ps2]\nname = PlayStation 2\nmaker = Sony\next = iso chd cso elf\nrun = /usr/libexec/banana/run-ps2 %ROM%\nperf = steady\nflat = yes\n')
copy(ui,root/'usr/bin/banana-ui',0o755)
put(marker,b'sm7750-ps2-owner-test-v1\n')
