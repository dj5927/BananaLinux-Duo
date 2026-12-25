"""Emit only typed Output19 PS2 measurements to stdout, one JSON event per line."""
import json
import os
import re
import stat
import sys
import time

HEADER = re.compile(rb"Owner ARMSX2 direct-ROM test; render-only Vulkan (640x360|960x540),")
FIELDS = ("window gs_present publish queued full stale fail scan_ms record_ms read_ms "
          "mailbox_ms queue_age_ms metrics_valid speed_pct ee_ms gs_ms gpu_timer gpu_ms gpu_waits_per_field").split()
UNITS = {"window": "s", "gs_present": "/s", "publish": "/s"}
COUNTS = {"queued", "full", "stale", "fail"}
FLAGS = {"metrics_valid", "gpu_timer"}
PERF = re.compile("Owner ARMSX2 perf " + " ".join(
    key + "=" + ("([01])" if key in FLAGS else r"([0-9]{1,20})" if key in COUNTS
                 else r"([0-9]{1,12}[.][0-9]{1,6})") + UNITS.get(key, "")
    for key in FIELDS))
ACK = re.compile(r"Owner ARMSX2 result [0-9]+ (pause|resume) (pause_ok|resume_ok|failed|blocked) menu_token=[0-9]+")


def event(line):
    line = line.decode("ascii", "replace").strip()
    match = PERF.fullmatch(line)
    if match:
        data = {k: int(v) if k in COUNTS | FLAGS else float(v)
                for k, v in zip(FIELDS, match.groups())}
        if not data["metrics_valid"]:
            for k in ("speed_pct", "ee_ms", "gs_ms", "gpu_ms", "gpu_waits_per_field"):
                data.pop(k)
        elif not data["gpu_timer"]:
            data.pop("gpu_ms")
        return data
    match = ACK.fullmatch(line)
    if match and match[2] in (match[1] + "_ok", "failed", "blocked"):
        return {"command": match[1], "result": match[2]}
    if line == "PS2 first frame timeout; releasing game and presenter":
        return {"first_frame_timeout": True}
    if re.fullmatch(r"Owner ARMSX2 timeout [0-9]+ (pause|resume); no retry", line):
        return {"command_timeout": line.split()[4].rstrip(";")}


class Reader:
    def __init__(self):
        self.run = 0
        self.reset()

    def reset(self):
        self.pos = 0
        self.anchor = b""
        self.prefix = b""
        self.identity = None
        self.geometry = None
        self.skip = False

    def poll(self, path):
        try:
            fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
        except FileNotFoundError:
            self.reset()
            return
        with os.fdopen(fd, "rb") as stream:
            info = os.fstat(fd)
            if not stat.S_ISREG(info.st_mode):
                raise ValueError("Expected regular log")
            identity = (info.st_dev, info.st_ino)
            if (identity != self.identity or info.st_size < self.pos or
                    os.pread(fd, len(self.prefix), 0) != self.prefix or
                    os.pread(fd, len(self.anchor), self.pos - len(self.anchor)) != self.anchor):
                self.reset()
                self.identity = identity
            stream.seek(self.pos)
            for _ in range(1024):
                line = stream.readline(4096)
                if not line or (len(line) < 4096 and not line.endswith(b"\n")):
                    break
                if self.pos < 512:
                    self.prefix = (self.prefix + line)[:512]
                self.pos += len(line)
                self.anchor = (self.anchor + line)[-128:]
                skip = self.skip
                self.skip = not line.endswith(b"\n")
                if skip or self.skip:
                    continue
                header = HEADER.match(line)
                if header:
                    self.run += 1
                    self.geometry = header[1].decode()
                    item = {"start": True}
                else:
                    item = event(line)
                if self.geometry and item:
                    yield {"run": self.run, "output": self.geometry, **item}


if __name__ == "__main__":
    if sys.argv[1:] not in ([], ["--watch"]):
        sys.exit("Use --watch for multiple launches")
    reader = Reader()
    try:
        while True:
            for item in reader.poll("/data/banana/logs/owner-armsx2.log"):
                print(json.dumps(item), flush=True)
            if len(sys.argv) == 1:
                break
            time.sleep(0.5)
    except KeyboardInterrupt:
        pass
