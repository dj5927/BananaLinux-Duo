"""Check the real PS2 file bridge with synthetic engine completion times."""
from pathlib import Path
import runpy
import sys
import tempfile

bridge = runpy.run_path(sys.argv[1])["OwnerBridge"]
ui = Path(sys.argv[2]).read_text()
assert "ps2Menu.busy() && !ps2Menu.editorOpen() && !ps2Menu.recovery()" in ui
assert "ps2Pending ? std::min(normalWait, 12) : normalWait" in ui
assert "select.select([fifo],[],[],bridge.reply_wait())" in Path(sys.argv[1]).read_text()
with tempfile.TemporaryDirectory() as tmp:
    p = Path(tmp)
    now = [0]
    b = bridge(p, p / "status", lambda msg: None, lambda: now[0]/1000)
    b.admitted = True
    assert b.reply_wait() == .05
    for cmd, result, accelerated in [
            (b"BANANA_MENU PAUSE 1", "pause_ok", True),
            (b"BANANA_MENU RESUME 2", "resume_ok", True),
            (b"SAVE_STATE 2", "ok", False),
            (b"LOAD_STATE 2", "ok", False),
            (b"FAST_FORWARD", "fast_on", False)]:
        assert b.command(cmd)
        start = now[0]
        for elapsed in (0, 10, 100, 299, 301, 500):
            now[0] = start + elapsed
            assert b.reply_wait() == (.01 if accelerated and elapsed < 300 else .05)
        b.req.unlink()
        b.res.write_text(f"{b.seq} {result}\n")
        b.poll()
        assert b.pending is None and b.reply_wait() == .05
        if accelerated:
            op = cmd.split()[1].decode()
            assert b.status.read_text().splitlines()[1] == f"BANANA_MENU {op} OK {b.seq}"
print("PASS idle, menu bursts, slow acknowledgement, save/load and fast forward")
