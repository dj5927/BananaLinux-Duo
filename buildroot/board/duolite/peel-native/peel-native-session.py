#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Source-only candidate. No package or admission marker is installed yet.
Private 3DS NAND/SDMC view; no copy, legacy discovery, or migration.
"""
import fcntl, os, signal, stat, subprocess, sys
from pathlib import Path

BOARD=Path('/etc/banana/board')
COMPAT=Path('/sys/firmware/devicetree/base/compatible')
ADMISSION=Path('/usr/share/banana/duolite/peel-native-qualified')
APP=Path('/usr/lib/banana/peel-duolite')
DATA=Path('/data')
RUN=Path('/run/banana')
PROFILE='peel-duolite-native:sm6125:full-display-exclusive-v1\n'
REQUIRED=('library','play.sh','run-peel','manage.py','runtime/peel','runtime/peel-cia',
          'runtime/azahar_libretro.so','runtime/azahar_vulkan_libretro.so',
          'runtime/core-options.cfg','runtime/duolite')
def no_links(p):
    if not p.is_absolute() or any(x.is_symlink() for x in (*p.parents,p)):
        raise ValueError("Unexpected symbolic link or relative path")
    return p

def model(board, compat):
    if board!='duolite\n' or compat!=b'retroidpocket,duolite\0qcom,sm6125\0':
        raise ValueError("Only the exact SM6125 Duo Lite profile is admitted")
    return dict(BANANA_TOP='DSI-1',BANANA_BOTTOM='DP-1',BANANA_TOP_ROTATION='270',
                BANANA_TOUCH='4c80000.i2c',BANANA_TOUCH_TOP='4a88000.i2c',
                BANANA_SERIAL_MODESET='1')

def validate_runtime(app=APP, admission=ADMISSION):
    marker=no_links(admission)
    st=marker.stat()
    if not stat.S_ISREG(st.st_mode) or st.st_uid!=0 or st.st_mode&0o022 or marker.read_text()!=PROFILE:
        raise ValueError("Peel native full-display pilot not qualified")
    for p in (app,*app.parents):
        st=no_links(p).stat()
        if not stat.S_ISDIR(st.st_mode) or st.st_uid!=0 or st.st_mode&0o022:
            raise ValueError("Unsafe runtime root")
    for name in REQUIRED:
        p=no_links(app/name);st=p.stat()
        if not stat.S_ISREG(st.st_mode) or st.st_uid!=0 or st.st_mode&0o022:
            raise ValueError("Unsafe runtime file")
    for name in ('library','runtime/peel','runtime/peel-cia'):
        if not os.access(app/name,os.X_OK): raise ValueError("Runtime is not executable")
    if (app/'runtime/duolite').read_text()!='duolite\n':
        raise ValueError("Wrong runtime board marker")

def plan(data):
    state=no_links(data/'peel-duolite')
    # A first integration does not discover or import any predecessor.
    # If an unrelated path exists, refuse instead of shadowing its contents.
    if os.path.lexists(state/'legacy'):
        raise ValueError("Unexpected legacy path; not importing it")
    canonical=no_links(data/'saves/3ds/azahar')
    local=no_links(state/'save/Azahar')
    pairs=[(no_links(canonical/n),no_links(local/n)) for n in ('nand','sdmc')]
    for source,target in pairs:
        if source.exists() and not source.is_dir(): raise ValueError("Canonical directory is not a directory")
        if target.exists() and (not target.is_dir() or any(target.iterdir())):
            raise ValueError("Peel view is not empty; refusing to hide existing files")
    return pairs

def prepare(data):
    pairs=plan(data)
    for source,target in pairs:
        source.mkdir(parents=True,exist_ok=True);target.mkdir(parents=True,exist_ok=True)
    return pairs

def lock_path(run): return no_links(run/'nintendo-3ds-session.lock')

def mounted(parent_ns, fd):
    if os.stat('/proc/self/ns/mnt').st_ino==parent_ns:
        raise ValueError("Expected a private mount namespace")
    if not os.path.samestat(os.fstat(fd),lock_path(RUN).stat()):
        raise ValueError("Missing shared 3DS session lock")
    env=model(BOARD.read_text(),COMPAT.read_bytes())
    validate_runtime()
    for source,target in prepare(DATA):
        subprocess.run(['/bin/mount','-o','bind',str(source),str(target)],check=True)
        if not os.path.samefile(source,target):
            raise ValueError("Shared 3DS mount was not established")
    # A stable native state root for every title and backend. No caller
    # inherited driver/Peel overrides, app-local drivers or updater.
    env.update(PATH='/usr/bin:/bin:/usr/sbin:/sbin',HOME='/data/peel-duolite',
               XDG_CACHE_HOME='/data/peel-duolite/cache',LC_ALL='C.UTF-8')
    os.chdir(APP)
    os.set_inheritable(fd,True)
    os.execve(str(APP/'library'),[str(APP/'library')],env)

def launch():
    if os.geteuid()!=0: raise ValueError("Existing root exclusive-app session required")
    model(BOARD.read_text(),COMPAT.read_bytes())
    validate_runtime()
    # Confirm no conflicts before any persistent changes or mount operation.
    plan(DATA)
    fd=os.open(lock_path(RUN),os.O_CREAT|os.O_RDWR|os.O_NOFOLLOW,0o600)
    try:
        fcntl.flock(fd,fcntl.LOCK_EX|fcntl.LOCK_NB)
        ns=os.stat('/proc/self/ns/mnt').st_ino
        proc=subprocess.Popen(['/usr/bin/unshare','--mount','--propagation','private',
                               '/usr/bin/python3','-B',str(Path(__file__).resolve()),'_mounted',
                               str(ns),str(fd)],pass_fds=(fd,))
        for sig in (signal.SIGHUP,signal.SIGINT,signal.SIGTERM):
            signal.signal(sig,lambda s,_:proc.send_signal(s) if proc.poll() is None else None)
        return proc.wait()
    finally:
        os.close(fd)

if __name__=='__main__':
    try:
        if len(sys.argv)==4 and sys.argv[1]=='_mounted':
            mounted(int(sys.argv[2]),int(sys.argv[3]))
        elif sys.argv[1:]==['library']:
            raise SystemExit(launch())
        else: raise SystemExit(64)
    except (OSError,ValueError,subprocess.CalledProcessError) as e:
        print("Peel native: "+str(e),file=sys.stderr)
        raise SystemExit(69)
