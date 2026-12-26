"""Exercise the real profile merge from a trusted mounted PS2 launcher, without launching a game."""
import itertools
import os
from pathlib import Path
import runpy
import sys
import tempfile
import textwrap

root = Path(sys.argv[1]).resolve()
lib = root / "usr/libexec/banana"
launcher = lib / "run-owner-armsx2"
if not launcher.exists():
    lib /= "sm7750/ps2"
    launcher = lib / "supervisor.py"
sys.path.insert(0, str(lib))
from armsx2_owner_profile import launch_env

source = launcher.read_text()
start = "    from lite_profile import choices\n    from armsx2_owner_profile import ROWS\n"
end = "    output,N=output_geometry(opts)\n"
if source.count(start) != 1 or source.count(end) != 1 or source.count("ee.update(profile)") != 1:
    raise ValueError("review changed launcher")
merge = compile(textwrap.dedent(source[source.index(start):source.index(end)+len(end)]), str(launcher), "exec")
geometry = runpy.run_path(str(launcher))["output_geometry"]
keys = ("ps2_resolution", "ee_cycle_rate", "ee_cycle_skip", "turbo_speed", "ps2_output")
names = ("RESOLUTION", "EE_RATE", "EE_SKIP", "TURBO")
values = (("auto", "1", "1.5", "2"), ("auto", "0", "-1", "-2"),
          ("auto", "0", "1"), ("auto", "1.5", "2"), ("640x360", "960x540"))

def check(name, expected):
    key = "ps2/" + name
    os.environ["BANANA_GAME_KEY"] = key
    ctx = dict(os=os, DATA=base, rom=base/"roms"/key, launch_env=launch_env, output_geometry=geometry)
    exec(merge, ctx)
    env = {}
    env.update(ctx["profile"])
    actual = tuple(env["BANANA_OWNER_ARMSX2_"+k] for k in names) + (ctx["output"],)
    w, h = map(int, expected[-1].split("x"))
    if actual != expected or ctx["N"] != 64+w*h*4:
        raise ValueError((key, actual, expected, ctx["N"]))

with tempfile.TemporaryDirectory() as tmp:
    base = Path(tmp).resolve()
    data = base/"banana"
    data.mkdir()
    shelf = base/"roms/ps2"
    shelf.mkdir(parents=True)
    for name in ("Fixture.iso", "다른 게임.iso"):
        (shelf/name).touch()
    conf = data/"rpg-per-game.conf"
    default = ("auto",)*4 + ("640x360",)
    check("다른 게임.iso", default)
    prefix = "ps2/Fixture.iso".encode().hex()
    defaults = data/"emulator-defaults.conf"
    for n, vals in enumerate(itertools.product(*values[:-1]), 1):
        defaults.write_text("".join(f"ps2.{k} = {v}\n" for k,v in zip(keys, vals)))
        check("다른 게임.iso", vals + ("640x360",))
    for count, vals in enumerate(itertools.product(*values), 1):
        conf.write_text("".join(f"{prefix}.{k} = {v}\n" for k,v in zip(keys, vals)))
        check("Fixture.iso", vals)
    defaults.unlink()
    runs = sys.argv[2:]
    for run in runs:
        conf.write_bytes((Path(run)/"data/rpg-per-game.conf").read_bytes())
        check("Fixture.iso", ("1","0","0","1.5","960x540"))
        check("다른 게임.iso", default)
    print("PASS", launcher.name, n, "defaults,", count, "profiles,", len(runs), "replays and game isolation")
