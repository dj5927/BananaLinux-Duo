# SPDX-License-Identifier: MIT
"""Private nondevice test of the fixed three-child Qt/Weston protocol only.

The source image is independently reviewed and never changed.  The probe
extracts its own ordinary files as the unprivileged caller, stages only
fixture-local native QEMU support, then uses an isolated user/net/mount
namespace and per-child chroot.  It mounts no device or other host path.
This is real target software framebuffer capture, not physical scanout.
"""
import argparse
import array
import ctypes
import fcntl
import hashlib
import json
import os
from pathlib import Path
import re
import secrets
import shutil
import signal
import socket
import stat
import struct
import subprocess
import sys
import time


CTL = struct.Struct("<4sBBH16sQII")
FRAME = struct.Struct("<4sBBH16sQIIIIQ")
CREDS = struct.Struct("3i")
FORMAT = 0x34325258
FIXED = ("usr/bin/weston", "usr/lib/libweston-14/headless-backend.so",
         "usr/lib/weston/kiosk-shell.so", "usr/lib/weston/banana-parent-capture.so",
         "usr/libexec/banana/qt-weston-capture-peer", "usr/libexec/banana/qt-widget-diagnostic")
QPA = ("usr/lib/qt6/plugins/platforms/libqwayland.so",
       "usr/lib/qt6/plugins/platforms/libqwayland-generic.so")
HOST = ("/usr/bin/qemu-aarch64", "/lib64/ld-linux-x86-64.so.2",
        "/lib/x86_64-linux-gnu/libz.so.1", "/lib/x86_64-linux-gnu/libm.so.6",
        "/lib/x86_64-linux-gnu/libglib-2.0.so.0", "/lib/x86_64-linux-gnu/libc.so.6",
        "/lib/x86_64-linux-gnu/libpcre2-8.so.0",
        "/lib/x86_64-linux-gnu/libgcc_s.so.1")
HOST_LAZY_GCC_SHA="96c052980c61f341ed58c5286b8c4f14d798ddfd83bd72a2e80a4a8262b0a76f"
HOSTDIR = ".__qt_fixture_host"
OWNED_OUTPUT = False


def need(value, message):
    if not value:
        raise RuntimeError(message)


def sha(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def identity(path):
    need(path.is_file() and stat.S_ISREG(path.lstat().st_mode), "not ordinary file: " + str(path))
    return {"bytes": path.stat().st_size, "sha256": sha(path)}


def read(path):
    return json.loads(path.read_text())


def write(path, value):
    path.write_text(json.dumps(value, indent=2, sort_keys=True) + "\n")


def canonical(path):
    need(path.is_absolute() and path.resolve(strict=True) == path, "noncanonical path " + str(path))
    return path


def receipt(a):
    review = read(canonical(a.review))
    need(review["scope"] == "reviewed private fixed Qt projected root nondevice fixture only" and
         review["model"] == a.model and review["physical_qualified"] is False and
         review["distribution_approved"] is False,
         "wrong exact private review scope")
    need(review["candidate"] == identity(canonical(a.candidate)) and
         review["projection_receipt_sha256"] == sha(canonical(a.projection_receipt)),
         "projected image/proof identity drift")
    paths = set(review["artifacts"])
    need(set(FIXED) <= paths <= set(FIXED) | set(QPA) and paths & set(QPA),
         "exact reviewed fixed payload and QPA required")
    w, h = (1707, 960) if a.model == "lite" else (1920, 1080)
    need(review["geometry"] == {"width": w, "height": h}, "wrong model geometry")
    return review, w, h


def safe_tree(root):
    # Symlinks may be legitimate target aliases; never traverse them on the
    # host. No inherited or mounted physical block/character device.
    for p in root.rglob("*"):
        mode = p.lstat().st_mode
        need(stat.S_ISDIR(mode) or stat.S_ISREG(mode) or stat.S_ISLNK(mode),
             "nonordinary scratch node: " + str(p))


def files(root, review):
    actual = {}
    for rel, expected in review["artifacts"].items():
        p = canonical(root / rel)
        need(p.is_relative_to(root) and identity(p) == expected, "fixed artifact identity drift " + rel)
        actual[rel] = expected
    return actual


def ctl(sock, gen, kind, seq, a=0, b=0):
    packet = CTL.pack(b"BQC1", 1, kind, 0, gen, seq, a, b)
    need(sock.send(packet) == CTL.size, "short control send")


def frame(sock, gen, pid, kind, seq, w, h):
    raw, anc, flags, _ = sock.recvmsg(FRAME.size, socket.CMSG_SPACE(CREDS.size) + socket.CMSG_SPACE(32),
                                     socket.MSG_CMSG_CLOEXEC)
    credentials = []
    foreign = False
    for level, key, value in anc:
        if level == socket.SOL_SOCKET and key == socket.SCM_CREDENTIALS and len(value) == CREDS.size:
            credentials.append(CREDS.unpack(value))
        else:
            foreign = True
            if level == socket.SOL_SOCKET and key == socket.SCM_RIGHTS:
                fds = array.array("i")
                fds.frombytes(value[:len(value) - len(value) % fds.itemsize])
                for fd in fds:
                    os.close(fd)
    need(not foreign and not flags & (socket.MSG_TRUNC | socket.MSG_CTRUNC) and
         credentials == [(pid, os.getuid(), os.getgid())] and len(raw) == FRAME.size,
         "actual frame/control credentials or length")
    geom = (w, h, 4*w, FORMAT, 4*w*h if kind == 1 else 0) if kind in (1, 3) else (0, 0, 0, 0, 0)
    need(FRAME.unpack(raw) == (b"BQF1", 1, kind, 0, gen, seq, *geom), "actual frame packet identity")


def pixel(data, w, x, y):
    b, g, r, _ = data[(y*w+x)*4:(y*w+x)*4+4]
    return (r, g, b)


def sample(data, w, h):
    return [pixel(data, w, w//8, h//6), pixel(data, w, w//8, h//2),
            pixel(data, w, w//8, 5*h//6), pixel(data, w, w//2, h//2)]


def text(path):
    return path.read_text(errors="replace") if path.exists() else ""


def wait_for(predicate, children, seconds, message):
    stop = time.monotonic() + seconds
    while time.monotonic() < stop:
        if predicate():
            return
        need(all(p.poll() is None for p in children), "fixed child exited: " + message)
        time.sleep(0.03)
    raise RuntimeError(message)


def trace_check(log, qpafiles):
    # Actual guest path opens, not invented DRM/evdev usage based on ELF names.
    deny = re.compile(r"(?:open|openat|openat2|connect)\([^\n]*(?:/dev/dri(?:/|\b)|/dev/input(?:/|\b)|/dev/uinput\b|/run/seatd\b|/sys/class/drm\b)")
    need(not deny.search(log), "guest opened/connected physical display/input/seat path")
    if qpafiles:
        need(any("loaded library" in line and any("/" + p in line for p in qpafiles)
                 for line in log.splitlines()), "actual selected Qt Wayland plugin load trace missing")


def child(root, env, args, fds, log):
    parent=os.getpid()
    def jail():
        # Even if the outer bounded probe is interrupted, no exact fixture
        # child may outlive its supervisor. No global process-name kill.
        libc=ctypes.CDLL(None,use_errno=True)
        if libc.prctl(1,signal.SIGKILL,0,0,0)!=0 or os.getppid()!=parent:
            os._exit(78)
        os.chroot(root)
        os.chdir("/")
    path = "/" + HOSTDIR
    command = [path + "/ld-linux-x86-64.so.2", "--library-path", path,
               path + "/qemu-aarch64", "-L", "/", "-strace", *args]
    with log.open("xb") as stream:
        return subprocess.Popen(command, env=env, stdout=stream, stderr=stream,
                                close_fds=True, pass_fds=tuple(fds), preexec_fn=jail,
                                start_new_session=True)


def run_inner(a, root, review, w, h):
    global OWNED_OUTPUT
    need(os.getuid() == 0 and os.readlink("/proc/self/ns/net") != a.parent_netns and
         set(os.sched_getaffinity(0)) == set(map(int, a.cpus.split(","))) and
         len(os.sched_getaffinity(0)) == 2, "isolated two-CPU scratch test required")
    prep = read(a.output / "scratch-preparation.json")
    need(prep["candidate"] == review["candidate"] and prep["review_sha256"] == sha(a.review),
         "scratch preparation drift")
    uidmap=Path("/proc/self/uid_map").read_text().split()
    gidmap=Path("/proc/self/gid_map").read_text().split()
    need(prep["caller_uid"] != 0 and uidmap == ["0",str(prep["caller_uid"]),"1"] and
         gidmap == ["0",str(prep["caller_gid"]),"1"] and
         os.readlink("/proc/self/ns/mnt") != prep["parent_mountns"],
         "actual mapped nonroot caller and separate mount namespace required")
    OWNED_OUTPUT=True
    actual = files(root, review)
    need({p.name: identity(p) for p in (root/HOSTDIR).iterdir()} == prep["fixture_host"],
         "fixture-only host QEMU files drift")
    safe_tree(root)
    gen = secrets.token_bytes(16)
    run = canonical(root / "run")
    banana = run / "banana"
    if not banana.exists():
        banana.mkdir(mode=0o700)
    canonical(banana)
    runtime = banana / ("qt-" + gen.hex())
    runtime.mkdir(mode=0o700)
    base = {"PATH": "/usr/bin:/bin", "HOME": "/tmp", "LC_ALL": "C.UTF-8", "TZ": "UTC",
            "XDG_RUNTIME_DIR": "/run/banana/" + runtime.name, "BANANA_QT_GENERATION": gen.hex(),
            "BANANA_QT_WIDTH": str(w), "BANANA_QT_HEIGHT": str(h), "BANANA_QT_PARENT_PID": str(os.getpid())}
    authority, capture = socket.socketpair(socket.AF_UNIX, socket.SOCK_STREAM)
    module, parent_module = socket.socketpair(socket.AF_UNIX, socket.SOCK_SEQPACKET)
    peer, parent_peer = socket.socketpair(socket.AF_UNIX, socket.SOCK_SEQPACKET)
    parent_peer.setsockopt(socket.SOL_SOCKET, socket.SO_PASSCRED, 1)
    parent_peer.settimeout(4)
    parent_module.settimeout(2)
    fd = os.memfd_create("banana-qt-fixture-frame", os.MFD_CLOEXEC | os.MFD_ALLOW_SEALING)
    os.ftruncate(fd, w*h*4)
    fcntl.fcntl(fd, fcntl.F_ADD_SEALS, fcntl.F_SEAL_GROW | fcntl.F_SEAL_SHRINK | fcntl.F_SEAL_SEAL)
    procs = []
    logs = [a.output / n for n in ("weston-guest.log", "peer-guest.log", "widget-guest.log")]
    ps = ms = 0
    observations = []
    def mod(kind, x=0, y=0):
        nonlocal ms
        ms += 1
        ctl(parent_module, gen, kind, ms, x, y)
    def pic():
        nonlocal ps
        ps += 1
        ctl(parent_peer, gen, 5, ps)
        frame(parent_peer, gen, procs[1].pid, 1, ps, w, h)
        data = os.pread(fd, w*h*4, 0)
        need(len(data) == w*h*4, "short actual frame")
        return sample(data, w, h), hashlib.sha256(data).hexdigest()
    def expect(label, center):
        deadline = time.monotonic() + 5
        expected = [(24,56,96),(216,40,60),(35,170,90),center]
        while time.monotonic() < deadline:
            pixels, digest = pic()
            if pixels == expected:
                observations.append({"state": label, "actual_pixels": pixels, "actual_frame_sha256": digest})
                return
            time.sleep(0.04)
        raise RuntimeError("real captured colors missing: " + label + " " + str(pixels))
    try:
        args = ["/usr/bin/weston", "--backend=headless", "--renderer=pixman", "--shell=kiosk",
                "--socket=wayland-banana-qt", "--width="+str(w), "--height="+str(h), "--scale=1",
                "--transform=normal", "--no-config", "--modules=banana-parent-capture.so", "--idle-time=0"]
        procs.append(child(root, base | {"BANANA_QT_AUTHORITY_FD": str(authority.fileno()),
                           "BANANA_QT_INPUT_FD": str(module.fileno())}, args,
                           [authority.fileno(), module.fileno()], logs[0]))
        authority.close(); module.close()
        procs.append(child(root, base | {"BANANA_QT_CAPTURE_FD": str(capture.fileno()),
                           "BANANA_QT_FRAME_CONTROL_FD": str(peer.fileno()), "BANANA_QT_FRAME_FD": str(fd)},
                           ["/usr/libexec/banana/qt-weston-capture-peer"], [capture.fileno(), peer.fileno(), fd], logs[1]))
        capture.close(); peer.close()
        frame(parent_peer, gen, procs[1].pid, 3, 0, w, h)
        procs.append(child(root, base | {"WAYLAND_DISPLAY": "wayland-banana-qt", "QT_QPA_PLATFORM": "wayland",
                           "QT_DEBUG_PLUGINS": "1", "WAYLAND_DEBUG": "1"},
                           ["/usr/libexec/banana/qt-widget-diagnostic"], [], logs[2]))
        wait_for(lambda: "BANANA_QT_DIAG_EXPOSED qt=6.12.1 qpa=wayland width=%d height=%d dpr=1" % (w,h)
                 in text(logs[2]), procs, 6, "actual Qt fullscreen not exposed")
        expect("initial", (42,42,42))
        mod(1,5,1); mod(1,5,0)
        wait_for(lambda: "BANANA_QT_DIAG_INPUT confirm" in text(logs[2]),procs,3,"actual key not received")
        expect("confirm", (245,220,65))
        mod(2,3*w//4,3*h//4); mod(3,1,1); mod(3,1,0)
        wait_for(lambda: "BANANA_QT_DIAG_INPUT pointer-left" in text(logs[2]),procs,3,"actual click not received")
        expect("pointer", (42,42,42))
        mod(1,6,1); mod(1,6,0)
        need(procs[2].wait(timeout=3) == 0 and "BANANA_QT_DIAG_INPUT cancel" in text(logs[2]),
             "actual Qt Escape/exit failed")
        mod(4); ps += 1; ctl(parent_peer, gen, 4, ps)
        frame(parent_peer, gen, procs[1].pid, 2, ps, w, h)
        need(procs[1].wait(timeout=3) == 0 and procs[0].wait(timeout=3) == 0, "actual peer/compositor clean exit failed")
        for i, log in enumerate(logs):
            trace_check(text(log), [p for p in actual if p in QPA] if i == 2 else [])
        safe_tree(root)
        need(files(root,review)==actual, "actual fixed target bytes changed")
        result = {"scope":"actual fixed target QEMU software compositor/Widget capture only", "model":a.model,
                  "candidate":review["candidate"], "review_sha256":sha(a.review), "geometry":[w,h],
                  "artifacts":actual,"generation":gen.hex(),"observations":observations,
                  "actual_three_exit_codes":[p.returncode for p in procs],
                  "actual_qpa_trace":True,"actual_device_open_attempts":False,
                  "logs":{p.name:identity(p) for p in logs},
                  "physical_scanout_qualified":False,"physical_input_qualified":False,"distribution_approved":False}
        write(a.output/"actual-probe.json",result)
    finally:
        for p in procs:
            if p.poll() is None:
                os.killpg(p.pid,signal.SIGKILL)
                p.wait(timeout=5)
        for s in (authority,capture,module,parent_module,peer,parent_peer):
            s.close()
        os.close(fd)


def main(a):
    global OWNED_OUTPUT
    review,w,h=receipt(a)
    out=a.output
    need(out.is_absolute() and out.parent.resolve(strict=True)==out.parent and a.ack_private_probe,
         "new reviewed private scratch output required")
    root=out/"scratch-root"
    if a.inner:
        run_inner(a,canonical(root),review,w,h)
        return
    need(os.getuid()!=0 and not out.exists() and len(os.sched_getaffinity(0))==2 and
         set(os.sched_getaffinity(0))==set(map(int,a.cpus.split(","))) and
         os.readlink("/proc/self/ns/net")==a.parent_netns and shutil.disk_usage(out.parent).free>=40*1024**3,
         "unprivileged new local fixture output/resources required")
    avail=next(int(l.split()[1]) for l in Path("/proc/meminfo").read_text().splitlines() if l.startswith("MemAvailable:"))
    need(avail>=5*1024**2,"insufficient actual fixture memory")
    out.mkdir(mode=0o700)
    OWNED_OUTPUT=True
    listing=subprocess.check_output(["/usr/bin/unsquashfs","-ll",str(a.candidate)],text=True,timeout=60)
    need(not any(re.match(r"^[bcps]",line) for line in listing.splitlines()),"candidate contains special device/pipe/socket nodes")
    with (out/"scratch-extract.log").open("xb") as log:
        subprocess.run(["/usr/bin/unsquashfs","-processors","2","-no-progress","-d",str(root),str(a.candidate)],
                       stdout=log,stderr=subprocess.STDOUT,check=True,timeout=300)
    canonical(root);safe_tree(root);files(root,review)
    need(not (root/HOSTDIR).exists(),"fixture host directory already present")
    (root/HOSTDIR).mkdir(mode=0o700)
    for name in HOST:
        p=Path(name); source=p.resolve(strict=True)
        need(source.is_file(),"fixture-only native QEMU path absent")
        # Actual QEMU host glibc can lazily load native libgcc_s during
        # pthread_exit; ordinary ldd does not enumerate it. This specific
        # pinned x86_64 file is fixture-only, not the guest AArch64 provider.
        if p.name=="libgcc_s.so.1":
            need(sha(source)==HOST_LAZY_GCC_SHA,"fixture-only native unwind library identity drift")
        shutil.copyfile(source,root/HOSTDIR/p.name)
        os.chmod(root/HOSTDIR/p.name,0o755)
    prepare={"candidate":review["candidate"],"review_sha256":sha(a.review),
             "fixture_host":{p.name:identity(p) for p in (root/HOSTDIR).iterdir()},
             "fixture_qemu_version":subprocess.check_output([HOST[0],"--version"],text=True,timeout=10).splitlines()[0],
             "caller_uid":os.getuid(),"caller_gid":os.getgid(),"parent_mountns":os.readlink("/proc/self/ns/mnt"),
             "scratch_only":True,"ownership_metadata_fixture_not_physical":True}
    write(out/"scratch-preparation.json",prepare)
    cmd=["/usr/bin/unshare","--user","--map-root-user","--net","--mount","--",
         sys.executable,"-B",str(Path(__file__).resolve()),*sys.argv[1:],"--inner"]
    subprocess.run(cmd,check=True,timeout=120)
    need(identity(a.candidate)==review["candidate"],"source image identity changed")


if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("--model",choices=("lite","sm7750"),required=True)
    for n in ("candidate","projection-receipt","review","output"):
        p.add_argument("--"+n,type=Path,required=True)
    p.add_argument("--cpus",required=True)
    p.add_argument("--parent-netns",required=True)
    p.add_argument("--ack-private-probe",action="store_true")
    p.add_argument("--inner",action="store_true",help=argparse.SUPPRESS)
    a=p.parse_args()
    try:
        main(a)
    except (RuntimeError,OSError,ValueError,KeyError,subprocess.SubprocessError) as e:
        print("PRIVATE_QT_NONDEVICE_PROBE_FAILED:",e,file=sys.stderr)
        if OWNED_OUTPUT and a.output.is_dir() and a.output.resolve()==a.output and not (a.output/"actual-probe.json").exists():
            failure=a.output/("inner-failure.json" if a.inner else "outer-failure.json")
            if not failure.exists():
                write(failure,{"error":str(e),"physical_scanout_qualified":False,"distribution_approved":False})
        raise SystemExit(1)
