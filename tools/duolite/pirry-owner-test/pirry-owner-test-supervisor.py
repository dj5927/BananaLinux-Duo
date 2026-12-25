#!/usr/bin/python3
"""Private Pirry offscreen test supervisor. No canonical game/save mutations."""
import fcntl,hashlib,importlib.util,os,re,select,signal,stat,subprocess,sys,tempfile,time
from pathlib import Path
import xml.etree.ElementTree as ET

RUNTIME=Path("/usr/lib/banana/owner-saturn-test")
OWNER_SESSION="duolite-pirry-owner-test-v1"
def require(ok,message):
    if not ok:raise ValueError(message)
def immutable_file(path,limit=2*1024*1024):
    fd=os.open(path,os.O_RDONLY|os.O_NOFOLLOW|os.O_CLOEXEC|os.O_NONBLOCK)
    try:
        st=os.fstat(fd)
        require(stat.S_ISREG(st.st_mode) and st.st_uid==0 and st.st_gid==0 and not (st.st_mode&0o022) and
                os.fstatvfs(fd).f_flag&os.ST_RDONLY,"private owner file is not immutable "+str(path))
        require(0<st.st_size<=limit,"private immutable file size out of bounds "+str(path))
        with os.fdopen(fd,"rb",closefd=False) as stream:
            return stream.read(st.st_size+1)
    finally:os.close(fd)
def preflight_files():
    for name,expected in (("board",b"duolite\n"),("update-family",b"duolite-rgds-v1\n"),
        ("owner-local-test-only",b"duolite-owner-local-sd-test-not-ota-v1.0\n"),("duolite-pirry-owner-test",b"duolite-pirry-owner-test-v1\n")):
        require(immutable_file(Path("/etc/banana")/name)==expected,"private Pirry owner marker mismatch "+name)
    for denied in ("update-enabled","duolite-pirry-owner-qualified"):
        p=Path("/etc/banana")/denied
        require(not p.exists() and not p.is_symlink(),"public/OTA marker forbidden")
    require(os.access(RUNTIME/"yabasanshiro",os.X_OK) and not (RUNTIME/"yabasanshiro").is_symlink(),"missing private Pirry binary")
    require(hashlib.sha256(immutable_file(RUNTIME/"yabasanshiro",4*1024*1024)).hexdigest()==
            "3964f56ab91517cfb465229da7770037e0bfa44fbabc702cb2836ccdd9ecd310","private exact Pirry binary mismatch")
    expected={RUNTIME/"libSDL2-2.0.so.0":"1d6249c3e1cea0d456b9df0f234b33da58fd53ebc61972f8a1a2d9a580662209",
        Path("/usr/share/banana/pirry/fonts/Roboto-Regular.ttf"):"b2efabca5ea4bc56eea829713706b5cd0788b82aca153bd4adde9b1573933b4f",
        Path("/usr/share/banana/pirry/fonts/Roboto-Bold.ttf"):"9287925cae90ac480804094ff0876832065e2db116470da1f524d79ed9c18b70",
        Path("/usr/share/banana/pirry/fonts/entypo.ttf"):"395b3c06111715f2c803d6e7b3b8b65824fccd5a6e67c586d6f4e7cd6f00bb0a"}
    for path,sha in expected.items():
        require(hashlib.sha256(immutable_file(path)).hexdigest()==sha,"private exact SDL/font mismatch "+str(path))
def test_data_root(data):
    require(data.is_absolute() and data.resolve(strict=True)==data,"noncanonical test data root")
    parts=("banana","owner-sa-test","pirry")
    fd=os.open(data,os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW|os.O_CLOEXEC)
    try:
        for part in parts:
            try:os.mkdir(part,0o700,dir_fd=fd)
            except FileExistsError:pass
            nxt=os.open(part,os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW|os.O_CLOEXEC,dir_fd=fd)
            os.close(fd);fd=nxt
        lock=os.open(".session.lock",os.O_CREAT|os.O_RDWR|os.O_NOFOLLOW|os.O_CLOEXEC,0o600,dir_fd=fd)
        try:
            st=os.fstat(lock)
            require(stat.S_ISREG(st.st_mode) and st.st_nlink==1,"unsafe private Saturn session lock")
            fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        except BaseException:
            os.close(lock);raise
        return data.joinpath(*parts),lock
    finally:os.close(fd)
def check_test_storage(root):
    # A hard link would make otherwise-isolated backup writes affect another
    # inode alias; never adopt it. Reject non-directory storage ancestors.
    for parts in (("saves",),("saves","saturn"),("states",),("states","saturn"),("states","saturn","pirry-lite"),("banana",)):
        path=root.joinpath(*parts)
        if path.exists() or path.is_symlink():
            require(stat.S_ISDIR(path.lstat().st_mode),"unsafe private Saturn storage ancestor")
    for name in ("saves/saturn/backup.bin","logs/pirry-test.log"):
        path=root/name
        if path.exists() or path.is_symlink():
            st=path.lstat()
            require(stat.S_ISREG(st.st_mode) and st.st_nlink==1,"unsafe private Saturn mutable file")
def original_supervisor():
    p=Path(__file__).resolve().with_name("saturn-supervisor.py")
    spec=importlib.util.spec_from_file_location("saturn_base",p)
    m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m
def set_inputs(run):
    path=run/"home/.emulationstation/es_input.cfg"
    root=ET.parse(path)
    pad=root.find("inputConfig")
    require(pad is not None,"missing exact private pad map")
    pad.set("deviceName","Retroid Pocket Duo Lite Gamepad")
    pad.set("deviceGUID","0300bb1b242f00000100000001000000")
    root.write(path,encoding="utf-8")
def run(rom):
    require(os.environ.get("BANANA_SATURN_OWNER_TEST_SESSION")==OWNER_SESSION,"private parent session required")
    preflight_files()
    require(os.environ.get("BANANA_TOP")=="DSI-1" and os.environ.get("BANANA_BOTTOM")=="DP-1" and
            os.environ.get("BANANA_TOP_ROTATION")=="270" and os.environ.get("BANANA_TOUCH_TOP")=="4a88000.i2c" and
            os.environ.get("BANANA_TOUCH")=="4c80000.i2c","private exact display/touch identity required")
    lease_text=os.environ.get("BANANA_DRM_LEASE_FD","")
    require(re.fullmatch(r"[1-9][0-9]{0,9}",lease_text) is not None,"invalid parent lease")
    lease=int(lease_text);require(lease>=3 and stat.S_ISCHR(os.fstat(lease).st_mode),"not a native DRM descriptor")
    require(os.environ.get("BANANA_RA_CMD")=="/run/banana/retroarch.cmd","invalid parent command path")
    fd=os.open("/run/banana/retroarch.cmd",os.O_RDWR|os.O_NONBLOCK|os.O_CLOEXEC|os.O_NOFOLLOW)
    lock=None
    try:
        require(stat.S_ISFIFO(os.fstat(fd).st_mode),"invalid parent command FIFO")
        probe_env={k:v for k,v in os.environ.items() if k not in ("LD_PRELOAD","LD_AUDIT","LD_LIBRARY_PATH","DISPLAY","WAYLAND_DISPLAY","SDL_KMSDRM_FIRST")}
        probe_env["BANANAFRONT_DUOLITE_PORTRAIT"]="1"
        subprocess.run(["/usr/bin/bananafront","--duo-display-probe"],env=probe_env,pass_fds=(lease,),timeout=10,check=True)
        # Immutable files and actual read-only native lease are checked
        # before creating any private data.
        require(rom.is_absolute() and rom.is_file() and not rom.is_symlink() and len(os.fsencode(rom))<256 and rom.suffix.lower() in (".chd",".cue",".iso",".m3u"),"invalid owned test disc path")
        rom=rom.resolve(strict=True)
        require(len(os.fsencode(rom))<256,"invalid canonical owned test disc path")
        root,lock=test_data_root(Path("/data"))
        check_test_storage(root)
        base=original_supervisor()
        runtime=Path("/run/banana")
        require(runtime.is_dir() and not runtime.is_symlink(),"invalid private run directory")
        stop=False
        def halt(*_):
            nonlocal stop;stop=True
        for sig in (signal.SIGINT,signal.SIGTERM,signal.SIGHUP):signal.signal(sig,halt)
        status=os.environ.get("BANANA_EASY_STATUS_FILE","")
        def report(phase,detail=""):
            if re.fullmatch(r"/run/banana/mkxp-status-[0-9]+",status):
                tmpfd,name=tempfile.mkstemp(prefix="pirry-status-",dir=runtime)
                try:
                    with os.fdopen(tmpfd,"w") as stream:stream.write(phase+"\n"+detail+"\n")
                    os.replace(name,status)
                finally:
                    if os.path.lexists(name):os.unlink(name)
        with tempfile.TemporaryDirectory(prefix="pirry-owner-",dir=runtime) as tmp:
            work=Path(tmp);report("starting","Pirry TEST")
            # Pass the isolated data root to the same exact 8MiB backup guard
            # and config generator. No existing canonical Saturn state used.
            env,args=base.prepare(root,work,rom,str(rom),True)
            set_inputs(work)
            env.update(SDL_VIDEODRIVER="offscreen",SDL_BANANA_PANELS="top",SDL_BANANA_TOP="DSI-1",
                       SDL_AUDIODRIVER="alsa",BANANA_SATURN_OWNER_TEST="1",BANANA_SATURN_OWNER_TEST_SESSION=OWNER_SESSION,
                       BANANA_SATURN_LITE_NATIVE="1",LD_LIBRARY_PATH=str(RUNTIME))
            for k in ("BANANA_QUICK_REQUEST","BANANA_QUICK_RESULT","LD_PRELOAD","LD_AUDIT","BANANA_SATURN_OSD_KOREAN_FONT",
                      "SDL_KMSDRM_FIRST","SDL_BANANA_READBACK","DISPLAY","WAYLAND_DISPLAY"):
                env.pop(k,None)
            # Stock source/strict SDL2 handle actual leased display; no game
            # state claim, no QuickBridge saves/loads or RA network.
            logs=root/"logs";base.lite_dir(logs,create=True)
            logfd=os.open(logs/"pirry-test.log",os.O_WRONLY|os.O_CREAT|os.O_NOFOLLOW|os.O_CLOEXEC|os.O_NONBLOCK,0o600)
            with os.fdopen(logfd,"wb",buffering=0) as log:
                st=os.fstat(logfd)
                require(stat.S_ISREG(st.st_mode) and st.st_nlink==1,"unsafe private Pirry log")
                os.ftruncate(logfd,0)
                child=subprocess.Popen([str(RUNTIME/"yabasanshiro"),*args],cwd=work,env=env,
                    pass_fds=(lease,),stdin=subprocess.DEVNULL,stdout=log,stderr=subprocess.STDOUT)
                def graceful():
                    if child.poll() is not None:return child.returncode
                    (work/"quit").touch(exist_ok=True)
                    try:return child.wait(timeout=5)
                    except subprocess.TimeoutExpired:child.terminate()
                    try:return child.wait(timeout=2)
                    except subprocess.TimeoutExpired:child.kill();child.wait();return 69
                try:
                    ready=False;deadline=time.monotonic()+45;buf=b""
                    while child.poll() is None and not stop:
                        readyfile=work/"ready"
                        if not ready and readyfile.is_file() and not readyfile.is_symlink() and readyfile.read_bytes()==b"ready\n":
                            ready=True;report("running","Pirry TEST first valid presented frame")
                        if not ready and time.monotonic()>deadline:raise RuntimeError("Pirry owner test first-frame timeout")
                        if select.select([fd],[],[],.05)[0]:
                            try:buf+=os.read(fd,4096)
                            except BlockingIOError:continue
                            lines=buf.split(b"\n");buf=lines.pop()[-4096:]
                            for cmd in lines:
                                cmd=cmd.strip()
                                if cmd==b"QUIT":stop=True
                                # The private diagnostic frontend advertises QUIT only.
                    if stop:
                        result=graceful()
                        if result!=0:raise RuntimeError("Pirry owner test graceful exit failed "+str(result))
                        return 0
                    if not ready or child.returncode!=0:raise RuntimeError("Pirry owner test refused/exited "+str(child.returncode))
                    return 0
                except (ValueError,OSError,RuntimeError) as e:
                    print(e,file=sys.stderr);report("failed","See private Pirry test log");return 69
                finally:graceful()
    finally:
        os.close(fd)
        if lock is not None:os.close(lock)
if __name__=="__main__":
    try:
        if len(sys.argv)!=2:raise ValueError("exact one owned disc path required")
        raise SystemExit(run(Path(sys.argv[1])))
    except (ValueError,OSError,RuntimeError,subprocess.SubprocessError) as e:
        print(e,file=sys.stderr);raise SystemExit(69)
