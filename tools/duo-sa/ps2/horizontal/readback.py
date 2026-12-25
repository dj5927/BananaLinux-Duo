"""Verify a trusted Lite root reads the settings produced by the evdev replays."""
from pathlib import Path
import runpy
import sys

root, *runs = map(Path, sys.argv[1:])
if not runs:
    raise SystemExit("supply extracted root and at least one replay directory")
tools = root / "usr/libexec/banana"
choices = runpy.run_path(str(tools / "lite_profile.py"))["choices"]
geometry = runpy.run_path(str(tools / "run-owner-armsx2"))["output_geometry"]
expected = dict(ps2_resolution="1", ee_cycle_rate="0", ee_cycle_skip="0",
                turbo_speed="1.5", ps2_output="960x540")
for run in runs:
    data = run / "data"
    opts = choices(data, "ps2/Fixture.iso", "ps2")
    if opts != expected or geometry(opts) != ("960x540", 64 + 960*540*4):
        raise SystemExit(f"{run} incorrect launch options {opts}")
    other = choices(data, "ps2/Other.iso", "ps2")
    if other or geometry(other) != ("640x360", 64 + 640*360*4):
        raise SystemExit(f"{run} settings leaked into a different game")
print(f"PASS {len(runs)} launcher profiles and isolated output sizes")
