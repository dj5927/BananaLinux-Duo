#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Offline geometry assertions for the OpenABL v1.4 exit contract.

Not an uninstaller: no device paths, Android recovery requests or live I/O.
Only generated, disposable sparse files are used to check expected GPT geometry.
The firmware itself and recovery data erasure are not executed by these tests.
"""
from dataclasses import replace
from pathlib import Path
import struct
import tempfile
import unittest
import uuid

import installer as i


def stock_fixture(sectors):
    protected = tuple(
        i.Partition(n, i.BASIC, str(uuid.uuid4()), 40+2*(n-1),
                    41+2*(n-1), 0, f"fixture-{n}")
        for n in range(1, 87)
    )
    userdata = i.Partition(87, i.BASIC, str(uuid.uuid4()), 28990464,
                           sectors-34, 0, "userdata")
    return i.GPT(sectors, 34, sectors-34, str(uuid.uuid4()), 88,
                 protected+(userdata,))


def fixture_readback(directory, filename, layout):
    """Serialize only a test fixture to a fresh file owned by TemporaryDirectory."""
    path = Path(directory)/filename
    with path.open("xb") as f:
        f.truncate(layout.sectors*i.SECTOR)
        mbr = bytearray(i.SECTOR)
        mbr[450] = 0xee
        struct.pack_into("<II", mbr, 454, 1, 0xffffffff)
        mbr[510:512] = b"\x55\xaa"
        f.write(mbr)
        for at, block in i.encode_gpt(layout):
            f.seek(at*i.SECTOR)
            f.write(block)
    return i.inspect_file(path)


class RecoveryContract(unittest.TestCase):
    def test_stock_to_install_to_expected_exit_geometry(self):
        # OpenABL v1.4 Core/Gpt.c AfterUserdata and removal: compare by
        # physical start, not partition name or GPT index. Model the expected
        # extent only; no claim that Android data has been restored.
        for sectors, capacity in [(122142720, 16), (244285440, 32)]:
            with self.subTest(sectors=sectors), tempfile.TemporaryDirectory() as d:
                original = fixture_readback(d, "stock.img", stock_fixture(sectors))
                installed, _ = i.plan(original, capacity)
                installed = fixture_readback(d, "installed.img", installed)
                ud = next(p for p in installed.partitions if p.name == "userdata")
                removed = tuple(p for p in installed.partitions if p.start > ud.end)
                self.assertEqual(removed, installed.partitions[-4:])
                self.assertEqual(tuple(p.name for p in removed), i.LABELS)
                keep = tuple(p for p in installed.partitions if p.start <= ud.end)
                self.assertTrue(all(p.end < ud.start for p in keep if p != ud))
                self.assertEqual(keep[:-1], original.partitions[:-1])
                expected = replace(installed, partitions=keep[:-1]+(
                    replace(ud, end=installed.last),))
                expected = fixture_readback(d, "expected-exit.img", expected)
                self.assertEqual(expected.partitions, original.partitions)
                self.assertEqual(expected.disk_id, original.disk_id)
                self.assertEqual(expected.first, original.first)
                self.assertEqual(expected.last, original.last)
                # Geometry restored does not imply OEM table bytes restored.
                self.assertEqual(original.entries, 88)
                self.assertEqual(expected.entries, 128)
                self.assertNotEqual(expected.fingerprint(), original.fingerprint())

    def test_foreign_trailing_partitions_are_not_protected_by_name(self):
        original = stock_fixture(244285440)
        installed, _ = i.plan(original, 32)
        ud = installed.partitions[86]
        renamed = replace(installed.partitions[-1], name="unrelated-data")
        # Upstream's physical-order classification would also include this;
        # our installer MUST refuse a disk already containing trailing entries.
        self.assertGreater(renamed.start, ud.end)
        foreign = replace(installed, partitions=installed.partitions[:-1]+(renamed,))
        with self.assertRaisesRegex(i.Refusal, "trailing"):
            i.plan(foreign, 16)

    def test_stock_has_no_exit_partitions(self):
        for sectors in (122142720, 244285440):
            layout = stock_fixture(sectors)
            ud = layout.partitions[-1]
            self.assertEqual([p for p in layout.partitions if p.start > ud.end], [])


if __name__ == "__main__":
    unittest.main(verbosity=2)
