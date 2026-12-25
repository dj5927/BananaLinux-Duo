"""Exercise the launcher with fake lease and display probes in a temporary tree."""
from pathlib import Path
import subprocess
import tempfile

with tempfile.TemporaryDirectory() as tmp:
    root = Path(tmp)

    def put(name, content):
        p = root / name
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(content)
        p.chmod(0o755)
        return p

    script = Path(__file__).with_name("run-mkxp-lite").read_text()
    for prefix in ("/data", "/run/", "/usr/", "/etc/"):
        script = script.replace(prefix, tmp + prefix)
    launcher = put("launch", script)
    put("usr/libexec/banana/duolite-launch-hardware",
        'duo_owner_sa_test() { return 0; }\nduo_top_lease() { test "$BANANA_DRM_LEASE_FD" = 9; }\n')
    put("usr/bin/bananafront", '#!/bin/sh\ntest "$1" = --duo-display-probe\n')
    put("usr/lib/banana/duolite-mkxp/mkxp/mkxp-z", "")
    put("usr/lib/banana/duolite-mkxp/common/lib/libSDL2-2.0.so.0", "")
    put("usr/libexec/banana/run-rpg", """#!/bin/sh
set -eu
test "$1" = mkxp
test "$2" = "$EXPECTED"
test "$BANANA_RPG_DATA" = "$ROOT/data"
test "$BANANA_SA_LAUNCHER" = "$ROOT/usr/libexec/banana/run-mkxp-lite"
test "$BANANA_SA_PAUSE_FILE" = "$ROOT/run/banana/rpg-pause-$$"
test "$SDL_VIDEODRIVER" = offscreen
test "$SDL_BANANA_TOP" = DSI-1
test "$SDL_AUDIODRIVER" = alsa
""")
    marker = put("etc/banana/mkxp-lite-test", "duolite-mkxp-test-v1\n")
    game = put("data/roms/한 글/Game.ini", "")
    env = dict(ROOT=tmp, EXPECTED=str(game), BANANA_DRM_LEASE_FD="9", BANANA_SYSTEM="mkxp",
               BANANA_TOUCH_TOP="4a88000.i2c", BANANA_TOUCH="4c80000.i2c",
               BANANA_MKXP_LITE_SESSION="duolite-mkxp-test-v1",
               BANANA_RA_CMD=tmp+"/run/banana/retroarch.cmd")

    def check(expected, *args, **extra):
        cmd = 'export BANANA_SA_PAUSE_FILE="$ROOT/run/banana/rpg-pause-$$"; exec "$@"'
        status = subprocess.run(["sh", "-c", cmd, "sh", launcher, *args], env={**env, **extra}).returncode
        if expected != status:
            raise SystemExit(f"expected {expected}, got {status}")

    check(0, game)
    check(0, "mkxp", game, BANANA_SA_RESTARTING="1")
    check(2, "mkxp", game)
    check(4, game, BANANA_DRM_LEASE_FD="")
    check(4, game, BANANA_TOUCH=env["BANANA_TOUCH_TOP"])
    check(4, game, BANANA_RA_CMD="")
    link = game.with_suffix(".link")
    link.symlink_to(game)
    check(2, link)
    marker.write_text("wrong")
    check(4, game)
    print("PASS 8 launcher cases")
