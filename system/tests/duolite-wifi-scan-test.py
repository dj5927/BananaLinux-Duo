#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""In-memory datagram protocol tests for the pinned Lite scan helper."""
from contextlib import contextmanager
import importlib.util
from pathlib import Path
import os
import socket
import stat
import tempfile
from types import SimpleNamespace
from unittest import mock
import time
import unittest

HELPER = Path(__file__).resolve().parents[2] / (
    "buildroot/board/duolite/rootfs/usr/libexec/banana/wifi-scan-duolite.py")
spec = importlib.util.spec_from_file_location("wifi_lite_scan", HELPER)
wifi = importlib.util.module_from_spec(spec)
spec.loader.exec_module(wifi)

HEADER = wifi.HEADER + b"\n"
TABLE = HEADER + b"00:00:00:00:00:00\t5745\t-58\t[WPA2-PSK-CCMP]\tABC\n"


class FixtureSocket:
    """Preserves order, response times, and receive timeouts without creating sockets."""
    def __init__(self, replies, root):
        self.replies = iter(replies)
        self.root = root
        self.events = []
        self.pending = []
        self.timeout = 0.125

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        return False

    def bind(self, path):
        assert Path(path).parent.parent == self.root

    def connect(self, path):
        assert Path(path) == self.root / "wlan0" or Path(path) == self.root / "not-a-socket"

    def settimeout(self, seconds):
        self.timeout = seconds

    def setblocking(self, enabled):
        assert not enabled

    def send(self, command):
        self.events.append(command)
        expected, responses = next(self.replies)
        assert command == expected, (command, expected)
        at = time.monotonic()
        for pause, packet in responses:
            at += pause
            self.pending.append((at, packet))
        return len(command)

    def recvmsg(self, _maximum):
        if not self.pending:
            time.sleep(self.timeout)
            raise socket.timeout
        at, data = self.pending[0]
        wait = max(0, at - time.monotonic())
        if wait > self.timeout:
            time.sleep(self.timeout)
            raise socket.timeout
        time.sleep(wait)
        self.pending.pop(0)
        if data == b"cancel-fixture":
            (self.root / "wifi-down-req").touch()
            raise socket.timeout
        return data, [], 0, None


@contextmanager
def fixture(replies, delayed_socket_checks=0):
    with tempfile.TemporaryDirectory(prefix="scan-fixture-") as temp:
        root = Path(temp)
        path = root / "wlan0"
        fake = FixtureSocket(replies, root)
        actual_lstat = Path.lstat
        def lstat(entry):
            nonlocal delayed_socket_checks
            if entry != path:
                return actual_lstat(entry)
            if delayed_socket_checks:
                delayed_socket_checks -= 1
                raise FileNotFoundError(2, "fixture socket not ready", str(entry))
            return SimpleNamespace(st_mode=stat.S_IFSOCK, st_uid=os.geteuid())
        with mock.patch.object(wifi.socket, "socket", return_value=fake), mock.patch.object(Path, "lstat", lstat):
            yield path, root, fake.events
        assert next(fake.replies, None) is None
        assert list(root.glob("wifi-scan-*")) == [], "temporary control directory leaked"


class WifiScan(unittest.TestCase):
    def list_plan(self, reply, notifications, table=TABLE):
        return [
            (b"ATTACH", [(0, b"OK\n")]), (b"SCAN use_id=1", [(0, reply), *notifications]),
            (b"SCAN_RESULTS", [(0, table)]), (b"DETACH", []),
        ]

    def test_fast_own_id_skips_old_autoscan(self):
        plan = self.list_plan(b"73\n", [(0, b"<3>CTRL-EVENT-SCAN-RESULTS id=72"),
            (0, b"<3>CTRL-EVENT-SCAN-RESULTS "), (0.04, b"<3>CTRL-EVENT-SCAN-STARTED id=73"),
            (0.12, b"<3>CTRL-EVENT-SCAN-RESULTS id=73")])
        with fixture(plan) as (socketpath, run, events):
            d = {}
            self.assertEqual(wifi.scan(socketpath, run, 0.8, d), TABLE)
            self.assertEqual(d["request"], "own")
            self.assertGreaterEqual(d["scan_complete_ms"], 100)
            self.assertLess(d["results_ready_ms"], 800)
            self.assertEqual(events[-2], b"SCAN_RESULTS")
            self.assertNotIn("ABC", str(d))
            print(f'fixture own results ready in {d["results_ready_ms"]} ms; legacy always slept 3000 ms')

    def test_cold_socket_becomes_ready_within_bound(self):
        d = {}
        plan = self.list_plan(b"70\n", [(0.04,b"<3>CTRL-EVENT-SCAN-RESULTS id=70")])
        with fixture(plan, delayed_socket_checks=2) as (socketpath, run, _):
            self.assertEqual(wifi.scan(socketpath, run, 0.8, d), TABLE)
        self.assertGreaterEqual(d["attach_sent_ms"], 85)

    def test_late_5ghz_after_legacy_wait_is_retained(self):
        d = {}
        plan = self.list_plan(b"71\n", [(0.10,b"<3>CTRL-EVENT-SCAN-STARTED id=71"),
                                        (3.15,b"<3>CTRL-EVENT-SCAN-RESULTS id=71")])
        with fixture(plan) as (socketpath, run, _):
            self.assertIn(b"\t5745\t", wifi.scan(socketpath, run, 5.0, d))
        self.assertGreaterEqual(d["scan_complete_ms"], 3000)
        print(f'fixture late 5 GHz row supplied after event at {d["scan_complete_ms"]} ms')

    def test_matching_result_before_command_reply(self):
        with fixture([(b"ATTACH", [(0, b"OK\n")]),
                      (b"SCAN use_id=1", [(0, b"<3>CTRL-EVENT-SCAN-RESULTS id=7"), (0, b"7\n")]),
                      (b"SCAN_RESULTS", [(0, HEADER)]), (b"DETACH", [])]) as (socketpath, run, _):
            self.assertEqual(wifi.scan(socketpath, run, 0.8), HEADER)

    def test_busy_shares_untagged_real_event_and_preserves_5ghz(self):
        d = {}
        with fixture(self.list_plan(b"FAIL-BUSY\n", [(0.05, b"<3>CTRL-EVENT-SCAN-RESULTS ")])) as (socketpath, run, _):
            self.assertEqual(wifi.scan(socketpath, run, 0.8, d), TABLE)
            self.assertEqual(d["request"], "shared-inflight")

    def test_wrong_id_timeout_never_reads_cached_table(self):
        d = {}
        with fixture([(b"ATTACH", [(0, b"OK\n")]),
                      (b"SCAN use_id=1", [(0, b"75\n"), (0, b"<3>CTRL-EVENT-SCAN-RESULTS id=74")]),
                      (b"DETACH", [])]) as (socketpath, run, events):
            with self.assertRaisesRegex(wifi.ScanError, "timeout"):
                wifi.scan(socketpath, run, 0.22, d)
            self.assertNotIn(b"SCAN_RESULTS", events)
            self.assertNotIn("scan_complete_ms", d)

    def test_failure_after_exact_start_distinct_from_no_bss(self):
        with fixture([(b"ATTACH", [(0,b"OK\n")]),
                      (b"SCAN use_id=1", [(0,b"8\n"), (0,b"<3>CTRL-EVENT-SCAN-STARTED id=8"),
                                      (.02,b"<3>CTRL-EVENT-SCAN-FAILED ret=-16")]),
                      (b"DETACH", [])]) as (socketpath, run, events):
            with self.assertRaisesRegex(wifi.ScanError, "scan-failed"):
                wifi.scan(socketpath, run, 0.8)
            self.assertNotIn(b"SCAN_RESULTS", events)

    def test_retry_not_mistaken_for_failure(self):
        notices = [(0,b"<3>CTRL-EVENT-SCAN-STARTED id=11"),
                   (0,b"<3>CTRL-EVENT-SCAN-FAILED ret=-16 retry=1"),
                   (.04,b"<3>CTRL-EVENT-SCAN-RESULTS id=11")]
        with fixture(self.list_plan(b"11\n", notices)) as (socketpath, run, _):
            self.assertEqual(wifi.scan(socketpath, run, 0.8), TABLE)

    def test_shutdown_cancels_while_waiting(self):
        with fixture([(b"ATTACH", [(0,b"OK\n")]),
                      (b"SCAN use_id=1", [(0,b"8\n"), (.02,b"cancel-fixture")]),
                      (b"DETACH", [])]) as (socketpath, run, events):
            with self.assertRaisesRegex(wifi.ScanError, "cancelled"):
                wifi.scan(socketpath, run, 0.8)
            self.assertNotIn(b"SCAN_RESULTS", events)

    def test_socket_and_result_shape_fail_closed(self):
        with fixture(self.list_plan(b"52\n", [(0,b"<3>CTRL-EVENT-SCAN-RESULTS id=52")], b"FAIL\n")) as (socketpath, run, _):
            with self.assertRaisesRegex(wifi.ScanError, "invalid-results"):
                wifi.scan(socketpath, run, 0.8)
        with tempfile.TemporaryDirectory(prefix="scan-wrong-") as temp:
            p = Path(temp)
            (p / "not-a-socket").touch()
            with mock.patch.object(wifi.socket, "socket", return_value=FixtureSocket([], p)):
                with self.assertRaisesRegex(wifi.ScanError, "unexpected-control-socket"):
                    wifi.scan(p / "not-a-socket", p, 0.3)


if __name__ == "__main__":
    unittest.main()
