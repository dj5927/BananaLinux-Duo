"""SM7750 private PPSSPP child transport. Called by the direct parent only."""
import os
import socket
import subprocess


def launch(argv, env, work, log, lease):
    board = env.get("BANANA_BOARD")
    required = {
        "BANANA_SM7750_SA_TOP_LEASE": board,
        "BANANA_OWNER_GPU_SA_LEASE": "sm7750-gles-v1",
        "BANANA_TOP": "DSI-1", "BANANA_BOTTOM": "DSI-2",
        "BANANA_TOP_ROTATION": "270",
        "BANANA_SA_PAUSE_FILE": f"/run/banana/rpg-pause-{os.getpid()}",
        "BANANA_DRM_LEASE_FD": str(lease),
        "BANANA_OWNER_GPU_WORKDIR": str(work),
    }
    if (board not in ("retroid-duo", "retroid-duo-lite-plus")
            or "BANANA_PSP_LITE_OFFSCREEN" in env
            or any(env.get(k) != v for k, v in required.items())):
        raise ValueError("wrong SM7750 panel or lower-menu session")
    if type(lease) is not int or not 3 <= lease <= 1048576:
        raise ValueError("bad lease descriptor")
    os.fstat(lease)  # before socketpair can reuse a closed descriptor
    control, peer = socket.socketpair(socket.AF_UNIX, socket.SOCK_DGRAM)
    try:
        control.setblocking(False)
        child = subprocess.Popen(
            argv, env=dict(env, BANANA_PSP_CONTROL=str(peer.fileno())),
            cwd=work, pass_fds=(lease, peer.fileno()), stdout=log,
            stderr=subprocess.STDOUT)
        return child, control
    except BaseException:
        control.close()
        raise
    finally:
        peer.close()
