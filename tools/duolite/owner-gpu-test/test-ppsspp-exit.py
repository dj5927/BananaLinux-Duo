#!/usr/bin/env python3
"""Source fixture for exact generated crash marker and supervisor exit results."""
import io, os, pathlib, runpy, tempfile
root=pathlib.Path(__file__).resolve().parent
m=runpy.run_path(str(root/"run-owner-ppsspp"))
reset=m["reset_failed_backend"]; validate=m["validate_exit"]
def refuses(f):
    try:f()
    except ValueError:return
    raise AssertionError("accepted unsafe state")
with tempfile.TemporaryDirectory() as t:
    home=pathlib.Path(t)
    logs=io.BytesIO()
    reset(home,logs)
    system=home/"memstick/PSP/SYSTEM"
    p=system/"FailedGraphicsBackends.txt"
    config=system/"ppsspp.ini"; config.write_bytes(b"config")
    save=home/"memstick/PSP/SAVEDATA"; save.mkdir()
    (save/"sentinel").write_bytes(b"save")
    p.write_bytes(b"OPENGL,VULKAN,ALL")
    reset(home,logs)
    assert not p.exists()
    assert b"OPENGL,VULKAN,ALL" in logs.getvalue()
    assert config.read_bytes()==b"config" and (save/"sentinel").read_bytes()==b"save"
    p.write_bytes(b"OPENGL"); reset(home,logs); assert not p.exists()
    p.write_bytes(b"IGNORE"); reset(home,logs); assert p.read_bytes()==b"IGNORE"; p.unlink()
    p.symlink_to(config); refuses(lambda:reset(home,logs)); p.unlink()
    os.link(config,p); refuses(lambda:reset(home,logs)); p.unlink()
    p.write_bytes(b"unexpected"); refuses(lambda:reset(home,logs)); assert p.read_bytes()==b"unexpected"; p.unlink()
    p.mkdir(); refuses(lambda:reset(home,logs))
    assert config.read_bytes()==b"config"
validate(None,True,0)
validate("parent FIFO QUIT",False,None)
for args in [(None,False,0),(None,True,70),("parent FIFO QUIT",True,70)]:
    refuses(lambda:validate(*args))
print("PASS pinned PSP generated marker reset; saves/config, IGNORE, aliases and malformed data preserved; failed exits nonzero")
