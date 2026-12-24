#!/usr/bin/python3
# SPDX-License-Identifier: MIT
"""Wait for the local Lite supplicant's actual scan completion; no credentials."""
import errno
import json
import os
from pathlib import Path
import re
import socket
import stat
import sys
import tempfile
import time

CONTROL = Path("/run/wpa_supplicant/wlan0")
RUNTIME = Path("/run/banana")
HEADER = b"bssid / frequency / signal level / flags / ssid"
EVENT = re.compile(rb"^<[0-9]+>(.*)$")
START = re.compile(rb"^CTRL-EVENT-SCAN-STARTED(?: id=([0-9]+))?$")
RESULT = re.compile(rb"^CTRL-EVENT-SCAN-RESULTS(?: id=([0-9]+))?$")
SCAN_ID = re.compile(rb"^[0-9]{1,10}$")
LIMIT = 9.0
POLL = 0.125


class ScanError(Exception):
    pass


def scan(control, runtime, limit=LIMIT, diagnostics=None):
    """Fixed local protocol. Filesystem and time overrides are for fixtures only."""
    begin = time.monotonic()
    deadline = begin + limit
    diagnostics = diagnostics if diagnostics is not None else {}
    cancel = runtime / "wifi-down-req"

    def stamp(field):
        diagnostics[field] = round((time.monotonic() - begin) * 1000)

    def check(end=deadline):
        if cancel.exists():
            raise ScanError("cancelled")
        remaining = end - time.monotonic()
        if remaining <= 0:
            raise ScanError("timeout")
        return remaining

    with tempfile.TemporaryDirectory(prefix="wifi-scan-", dir=runtime) as client:
        with socket.socket(socket.AF_UNIX, socket.SOCK_DGRAM) as sock:
            sock.bind(str(Path(client) / "control"))
            connect_end = min(deadline, begin + 0.75)
            while True:
                try:
                    check(connect_end)
                    info = control.lstat()
                    if not stat.S_ISSOCK(info.st_mode) or info.st_uid != os.geteuid():
                        raise ScanError("unexpected-control-socket")
                    sock.connect(str(control))
                    break
                except OSError as exc:
                    if exc.errno not in {errno.ENOENT, errno.ECONNREFUSED}:
                        raise
                    time.sleep(min(0.05, check(connect_end)))

            def receive(end):
                while True:
                    sock.settimeout(min(POLL, check(end)))
                    try:
                        packet, _, flags, _ = sock.recvmsg(65536)
                        if flags & socket.MSG_TRUNC:
                            raise ScanError("oversize-response")
                        return packet
                    except socket.timeout:
                        continue

            def request(command, events):
                check()
                stamp({b"ATTACH": "attach_sent_ms", b"SCAN use_id=1": "scan_sent_ms",
                       b"SCAN_RESULTS": "list_sent_ms"}[command])
                sock.send(command)
                end = min(deadline, time.monotonic() + 1.0)
                while True:
                    packet = receive(end)
                    event = EVENT.match(packet.rstrip(b" \r\n"))
                    if event:
                        # Keep an early completion delivered before SCAN's reply.
                        if len(events) < 64:
                            events.append(event[1])
                    else:
                        return packet

            try:
                if request(b"ATTACH", []) != b"OK\n":
                    raise ScanError("attach-rejected")
                stamp("attached_ms")
                events = []
                reply = request(b"SCAN use_id=1", events).strip()
                stamp("scan_ack_ms")
                busy = reply == b"FAIL-BUSY"
                if not busy and not SCAN_ID.fullmatch(reply):
                    raise ScanError("scan-rejected")
                diagnostics["request"] = "shared-inflight" if busy else "own"
                active = False
                while True:
                    check()
                    if events:
                        event = events.pop(0)
                    else:
                        message = EVENT.match(receive(deadline).rstrip(b" \r\n"))
                        if not message:
                            continue
                        event = message[1]
                    started = START.fullmatch(event)
                    if started and (busy or started[1] == reply):
                        if not active:
                            stamp("scan_started_ms")
                        active = True
                    finished = RESULT.fullmatch(event)
                    if finished and (busy or finished[1] == reply):
                        stamp("scan_complete_ms")
                        break
                    if event.startswith(b"CTRL-EVENT-SCAN-FAILED"):
                        diagnostics["scan_failure_seen"] = True
                        # Failures are not ID-tagged. Before our own start they
                        # could belong to background work; never declare success.
                        if active and b"retry=1" not in event.split():
                            raise ScanError("scan-failed")
                    if event.split(b" ", 1)[0] == b"CTRL-EVENT-TERMINATING":
                        raise ScanError("cancelled")
                table = request(b"SCAN_RESULTS", [])
                if table.partition(b"\n")[0] != HEADER:
                    raise ScanError("invalid-results")
                stamp("results_ready_ms")
                return table
            finally:
                # A clean DETACH removes this one temporary monitor.
                # A stopped supplicant must not delay or change the outcome.
                sock.setblocking(False)
                try:
                    sock.send(b"DETACH")
                except OSError:
                    pass


def safe_log(diagnostics):
    # one bounded last record in volatile storage; no SSIDs/BSSIDs/IP/passwords
    try:
        with tempfile.NamedTemporaryFile(dir=RUNTIME, prefix=".wifi-scan-", delete=False,
                                         mode="w", encoding="utf-8") as log:
            temp = Path(log.name)
            json.dump(diagnostics, log, sort_keys=True)
            log.write("\n")
        try:
            os.replace(temp, RUNTIME / "wifi-scan.last")
        finally:
            temp.unlink(missing_ok=True)
    except OSError:
        pass


def main():
    if len(sys.argv) != 4 or sys.argv[1] not in {"warm", "cold"}:
        return 2
    def milliseconds(value):
        return int(value) if re.fullmatch(r"[0-9]{1,8}", value) else None
    diagnostics = {"path": sys.argv[1], "lock_wait_ms": milliseconds(sys.argv[2]),
                   "supplicant_wait_ms": milliseconds(sys.argv[3])}
    start = time.monotonic()
    try:
        data = scan(CONTROL, RUNTIME, diagnostics=diagnostics)
    except (ScanError, OSError) as exc:
        reason = str(exc) if isinstance(exc, ScanError) else "control-io"
        diagnostics["result"] = reason
        print("BANANA_WIFI_SCAN_ERROR:" + reason)
        return 1
    else:
        diagnostics["result"] = "completed"
        sys.stdout.buffer.write(data)
        return 0
    finally:
        diagnostics["helper_elapsed_ms"] = round((time.monotonic() - start) * 1000)
        safe_log(diagnostics)


if __name__ == "__main__":
    raise SystemExit(main())
