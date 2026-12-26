"""Create a private overlay only. No registration or updates."""
import hashlib
import json
from pathlib import Path
import shutil
import sys

HERE = Path(__file__).resolve().parent
BASE = 'usr/lib/banana/sm7750-psp-test'
TOOLS = 'usr/libexec/banana/sm7750/psp'


def checked(p, digest):
    if hashlib.sha256(p.read_bytes()).hexdigest() != digest:
        raise ValueError(str(p))
    return p


def supervisor(path):
    s = checked(path, 'e6f676839218931038e6739fd6a14d00ee0af4648c02608e9c6932f85ea3c6eb').read_text()
    def splice(start, end, value):
        nonlocal s
        i = s.index(start)
        s = s[:i] + value + s[s.index(end, i):]
    splice('    need(exact(Path("/etc/banana/board")', '    need(all(os.environ', '''    board=subprocess.check_output(["/usr/bin/python3","-I","-B","-S","/usr/libexec/banana/sm7750/shared-owner-runtime.py"],text=True,timeout=4).strip()
    need(board in ("retroid-duo","retroid-duo-lite-plus"),"invalid board")
    need(exact(MARKER,b"sm7750-psp-owner-test-v1\\n"),"private PSP marker absent")
    expected={"BANANA_BOARD":board,"BANANA_SM7750_SA_TOP_LEASE":board,"BANANA_SYSTEM":"psp",
              "BANANA_TOP":"DSI-1","BANANA_BOTTOM":"DSI-2","BANANA_TOP_ROTATION":"270",
              "BANANA_RA_CMD":str(FIFO),"BANANA_SA_PAUSE_FILE":f"/run/banana/rpg-pause-{os.getpid()}",
              "BANANA_EASY_STATUS_FILE":f"/run/banana/mkxp-status-{os.getpid()}"}
''')
    splice('            env={k:v', '            env.update', '''            env=dict(expected, BANANA_DRM_LEASE_FD=str(lease), PATH="/usr/bin:/bin")
            audio="dummy" if os.getenv("ALSA_CONFIG_PATH")=="/usr/share/banana/sm7750/muted-alsa.conf" else "alsa"
            if os.getenv("ALSA_CONFIG_PATH"):
                env["ALSA_CONFIG_PATH"]=os.environ["ALSA_CONFIG_PATH"]
''')
    splice(',SDL_GAMECONTROLLERCONFIG_FILE=', '            playing =', ''',SDL_GAMECONTROLLERCONFIG_FILE=str(R/"ppsspp/assets/gamecontrollerdb.txt"))
            control=None
''')
    splice('                child=subprocess.Popen', '                deadline=', '''                from channel99 import launch
                child,control=launch(cmd,env,work,log,lease)
''')
    splice('                control.close()', '                forced=', '''                if control is not None:control.close()
''')
    s = (s.replace('Duo Lite', 'SM7750').replace('duolite-', 'sm7750-')
         .replace('if child and child.returncode is not None and not forced:', 'if sys.exc_info()[0] is None and child and child.returncode is not None and not forced:')
         .replace('/etc/banana/owner-gpu-test','/etc/banana/sm7750-psp-owner-test')
         .replace('owner-gpu-test','sm7750-psp-test')
         .replace('SDL_AUDIO_DRIVER="alsa",SDL_AUDIODRIVER="alsa"', 'SDL_AUDIO_DRIVER=audio,SDL_AUDIODRIVER=audio')
         .replace('except (ValueError,OSError,RuntimeError','except (subprocess.SubprocessError,ValueError,OSError,RuntimeError'))
    compile(s, 'supervisor.py', 'exec')
    return s


def stage(sm, lite, build, out):
    if out.exists() or (sm/'etc/banana/update-enabled').exists():
        raise ValueError('need unused overlay and private image')
    src = lite/'usr/libexec/banana'
    content = supervisor(src/'run-owner-ppsspp')
    abi = sm/'usr/lib/banana/offline-abi/PPSSPPSDL'
    root = out/BASE
    dest = out/TOOLS
    dest.mkdir(parents=True)
    (dest/'supervisor.py').write_text(content)
    for name, digest in [
        ('lite_profile.py','8367f22564a275f785f7eeb51bd128713fe4a0cf000d5ab2a05559bba92005b2'),
        ('lite_status.py','d51cfde35723b625d25bc81fefcaddca9b681bd51cde8daac4c14a0625693a7c')]:
        shutil.copyfile(checked(src/name,digest),dest/name)
    shutil.copyfile(HERE/'channel99.py',dest/'channel99.py')
    shutil.copytree(abi/'assets',root/'ppsspp/assets')
    for lib in abi.glob('*.so.*'):
        if lib.name != 'libSDL3.so.0':
            shutil.copyfile(lib,root/lib.name)
    shutil.copyfile(checked(build/'PPSSPPSDL','2ba1eb5c8dcc3024355891e1c8c58112e9bc85ef80d67a0838949360a7d18a4a'),root/'ppsspp/PPSSPPSDL')
    (root/'ppsspp/PPSSPPSDL').chmod(0o755)
    shutil.copyfile(checked(build/'libSDL3.so.0','3c18331841f5b139ba86a89f434fc95fcb3e4117166b6dcc1bcd1d9bafe9ed90'),root/'libSDL3.so.0')
    rows = [dict(path=str(p.relative_to(root)), bytes=p.stat().st_size,
                 sha256=hashlib.sha256(p.read_bytes()).hexdigest())
            for p in sorted(root.rglob('*')) if p.is_file()]
    (root/'ppsspp-owner-manifest.json').write_text(json.dumps(dict(
        scope='sm7750-owner-ppsspp-gles-test-v1',files=rows),sort_keys=True))
    marker = out/'etc/banana/sm7750-psp-owner-test'
    marker.parent.mkdir(parents=True)
    marker.write_text('sm7750-psp-owner-test-v1\n')
    print('private overlay',len(rows),'components')


if __name__ == '__main__':
    stage(*map(Path,sys.argv[1:]))
