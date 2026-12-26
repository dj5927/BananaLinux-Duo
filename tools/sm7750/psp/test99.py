"""Run in the directory containing the static AArch64 probe99."""
from channel99 import launch
import os
import shutil
from pathlib import Path

work = Path.cwd()
cmd = [shutil.which("qemu-aarch64"), "./probe99"]
assert cmd[0] and Path("probe99").is_file()


def count():
    return len(os.listdir("/proc/self/fd"))


with open(os.devnull, "rb") as fake:
    lease = fake.fileno()
    baseline = count()
    for board in ("retroid-duo", "retroid-duo-lite-plus"):
        env = dict(BANANA_BOARD=board, BANANA_SM7750_SA_TOP_LEASE=board,
                   BANANA_TOP="DSI-1", BANANA_BOTTOM="DSI-2", BANANA_TOP_ROTATION="270",
                   BANANA_OWNER_GPU_SA_LEASE="sm7750-gles-v1",
                   BANANA_OWNER_GPU_WORKDIR=str(work), BANANA_DRM_LEASE_FD=str(lease),
                   BANANA_SA_PAUSE_FILE=f"/run/banana/rpg-pause-{os.getpid()}",
                   BANANA_PSP_CONTROL="stale")
        for key in [*env, "BANANA_PSP_LITE_OFFSCREEN"]:
            if key == "BANANA_PSP_CONTROL":
                continue
            try:
                launch(["./missing"], dict(env, **{key: "wrong"}), work, None, lease)
            except ValueError:
                continue
            raise AssertionError(key)
        try:
            launch(["./missing"], env, work, None, lease)
        except FileNotFoundError:
            pass
        else:
            raise AssertionError("unexpected exec")
        for _ in range(20):
            child, control = launch(cmd, env, work, None, lease)
            with child, control:
                control.settimeout(4)
                assert control.recv(2) == b"G"
                control.send(b"P")
                assert control.recv(2) == b"M"
                assert child.wait(timeout=4) == 0
            assert count() == baseline and env["BANANA_PSP_CONTROL"] == "stale"
        print(board, "PASS 20 direct ARM children and 10 invalid sessions")
try:
    launch(cmd, env, work, None, lease)
except OSError:
    pass
else:
    raise AssertionError("closed descriptor reused")
