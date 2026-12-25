"""Compare lossless dashboard rendering and per-game settings after input replay."""
from pathlib import Path
import sys

STATES = ("running", "starting", "menu", "display", "performance", "changed")
files = [Path("ps2-" + state + ".png") for state in STATES]
files.append(Path("data/rpg-per-game.conf"))
for lang in ("ko", "en"):
    reference = Path(sys.argv[1] + "-" + lang)
    candidate = Path(sys.argv[2] + "-" + lang)
    if reference.samefile(candidate):
        raise SystemExit("expected independent output directories")
    for file in files:
        data = (reference / file).read_bytes()
        if not data or data != (candidate / file).read_bytes():
            raise SystemExit(f"{lang} mismatch in {file}")
    settings = (candidate / files[-1]).read_text().splitlines()
    for option in ("ps2_resolution = 1", "ee_cycle_rate = 0",
                   "ee_cycle_skip = 0", "turbo_speed = 1.5", "ps2_output = 960x540"):
        key = "ps2/Fixture.iso".encode().hex() + "." + option
        if settings.count(key) != 1:
            raise SystemExit(f"{lang} missing or duplicate field {key}")
    print(lang, "PASS six PS2 frames and per-game configuration")
