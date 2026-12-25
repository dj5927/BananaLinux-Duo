import json
from pathlib import Path
import tempfile
from capture import Reader, event

header = b"Owner ARMSX2 direct-ROM test; render-only Vulkan 640x360, private\n"
sample = (b"Owner ARMSX2 perf window=5.03s gs_present=60.0/s publish=30.0/s queued=154 full=2 stale=1 fail=0 "
          b"scan_ms=0.123 record_ms=0.321 read_ms=2.000 mailbox_ms=0.300 queue_age_ms=16.012 "
          b"metrics_valid=1 speed_pct=98.5 ee_ms=5.00 gs_ms=7.00 gpu_timer=0 gpu_ms=0.00 gpu_waits_per_field=0.00\n")
assert event(sample)["speed_pct"] == 98.5 and "gpu_ms" not in event(sample)
assert "speed_pct" not in event(sample.replace(b"valid=1", b"valid=0"))
assert event(sample.replace(b"timer=0", b"timer=1"))["gpu_ms"] == 0
assert event(sample.rstrip() + b" /private") is None
assert event(b"Owner ARMSX2 timeout 2 resume; no retry") == {"command_timeout":"resume"}
with tempfile.TemporaryDirectory() as tmp:
    path = Path(tmp) / "log"
    reader = Reader()
    def read():
        data = list(reader.poll(path))
        assert "private" not in json.dumps(data)
        return data
    assert not read()
    path.write_bytes(sample + header + b"/private\n" + sample[:40])
    assert read() == [{"run":1, "output":"640x360", "start":True}]
    assert not read()
    with path.open("ab") as out:
        out.write(sample[40:] + b"Owner ARMSX2 result 3 pause pause_ok menu_token=11\n")
    perf, ack = read()
    assert perf["publish"] == 30 and ack["result"] == "pause_ok"
    path.write_bytes(header.replace(b"640x360", b"960x540") + b"x"*5000 + sample + sample)
    start, perf = read()
    assert start["run"] == 2 and perf["output"] == "960x540"
    path.write_bytes(header + b"x"*5000 + sample + sample)
    assert read()[1]["output"] == "640x360"
    path.rename(path.with_suffix(".old"))
    path.write_bytes(header)
    assert read()[0]["run"] == 4
    path.unlink()
    path.symlink_to(path.with_suffix(".old"))
    try:
        read()
    except OSError:
        pass
    else:
        raise AssertionError("symlink followed")
print("PASS two geometries, telemetry validity, privacy, split lines, truncation, rotation and symlink refusal")
