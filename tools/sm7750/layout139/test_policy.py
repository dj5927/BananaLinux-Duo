"""Filesystem-only controller identity and mapping precedence checks."""
from pathlib import Path
import shutil
import tempfile

from face139 import BOARDS, NAME, GUID, configure


def simulate(base, board):
    p=base/"input0"
    (p/"capabilities").mkdir(parents=True)
    (p/"id").mkdir()
    (p/"name").write_text(NAME)
    (p/"phys").write_text("rsinput-gamepad/input0")
    for k,v in zip(["bustype","vendor","product","version"],["0003","2022","3001","0000"]):
        (p/"id"/k).write_text(v)
    # Fixed 64-bit sysfs fixtures. Buttons include south/east/north/west,
    # shoulders, select/start/guide, stick clicks and four d-pad buttons.
    word="7fdb" if board==BOARDS[1] else "7cdb"
    (p/"capabilities/key").write_text("f00000000 0 0 0 "+word+"000000000000 0 0 0 0")
    (p/"capabilities/abs").write_text("1b" if board==BOARDS[1] else "3f")
    return p


for board in BOARDS:
    with tempfile.TemporaryDirectory() as d:
        base=Path(d)
        settings=base/"settings.conf"
        other="03000000000000000000000000000000,External,a:b0,"
        old={"SDL_GAMECONTROLLERCONFIG":other+"\n"+GUID+",Stale,b:b1,"}
        env=old.copy()
        configure(env,board,settings,base)
        assert env==old
        p=simulate(base,board)
        copy=base/"input2"
        shutil.copytree(p,copy)
        configure(env,board,settings,base)
        assert env==old
        (copy/"id/vendor").write_text("0001")
        configure(env,board,settings,base)
        assert env["BANANA_FACE_LAYOUT"]=="nintendo"
        assert env["SDL_GAMECONTROLLERCONFIG"].splitlines()[0]==other
        assert "Stale" not in env["SDL_GAMECONTROLLERCONFIG"]
        settings.write_text("face_layout=nintendo\nface_layout = xbox\n")
        configure(env,board,settings,base)
        assert env["SDL_GAMECONTROLLERCONFIG"].count(GUID)==1
        assert "a:b0,b:b1,x:b3,y:b2" in env["SDL_GAMECONTROLLERCONFIG"]
        prior=env.copy()
        settings.write_text("face_layout=nintendo")
        (p/"capabilities/key").write_text("missing")
        configure(env,board,settings,base)
        assert env==prior
        print("PASS",board,"missing, duplicate, external, default, change, malformed")
