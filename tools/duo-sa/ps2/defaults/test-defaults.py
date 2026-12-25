"""Compare the private Lite UI choices with an extracted root, using temporary settings."""
from pathlib import Path
import itertools
import re
import runpy
import sys
import tempfile

source = (Path(sys.argv[1]) / "src/settings.cpp").read_text()
tools = Path(sys.argv[2]) / "usr/libexec/banana"
choices = runpy.run_path(str(tools / "lite_profile.py"))["choices"]
rows = runpy.run_path(str(tools / "armsx2_owner_profile.py"))["ROWS"]
fields = {}
for key, encoded in re.findall(r'df,"ps2\.([a-z0-9_]+)",\{[^}]*\},\{([^}]*)\}', source):
    fields[key] = re.findall(r'"([^"]+)"', encoded)
# Native fast_boot has an ELF-specific lock and stays outside the shared menu.
expected = {("ps2_resolution" if row[0] == "resolution" else row[0]):
            [item[0] for item in row[5]] for row in rows if row[0] != "fast_boot"}
assert fields == expected and len(fields) == 4, (fields, expected)
game = "ps2/테스트 게임.iso"
other = "ps2/다른 게임.chd"
prefix = game.encode().hex() + "."
with tempfile.TemporaryDirectory() as tmp:
    data = Path(tmp)
    local = data / "rpg-per-game.conf"
    count = 0
    for values in itertools.product(*fields.values()):
        config = dict(zip(fields, values))
        (data / "emulator-defaults.conf").write_text(
            "".join(f"ps2.{k} = {v}\n" for k, v in config.items()) +
            "ps2.ps2_output = 960x540\n")
        defaults = {k: v for k, v in config.items() if v != "auto"}
        local.write_text("")
        assert choices(data, game, "ps2") == defaults
        local.write_text(prefix + "ps2_resolution = 1.5\n" +
                         prefix + "ee_cycle_rate = auto\n" +
                         prefix + "ps2_output = 960x540\n")
        result = dict(defaults, ps2_resolution="1.5", ps2_output="960x540")
        result.pop("ee_cycle_rate", None)
        assert choices(data, game, "ps2") == result
        assert choices(data, other, "ps2") == defaults
        count += 1
    print("PASS", count, "default combinations, overrides and second game")
