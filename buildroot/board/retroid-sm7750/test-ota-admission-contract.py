#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""No live devices, firmware, bootloader or writable image operations."""
import copy
import importlib.util
from pathlib import Path
import unittest


def load(name):
    spec = importlib.util.spec_from_file_location(name, Path(__file__).with_name(name + ".py"))
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


c = load("ota-admission-contract")
data = load("owner-data-contract")


def geometry(model="retroid-duo", sectors=c.MIN_SECTORS):
    return [model, *c.MODELS[model], sectors, data.planned_layout(sectors)]


def mounts(model="retroid-duo", sectors=c.MIN_SECTORS):
    args = geometry(model, sectors)
    stamp = args[2]
    disk = {"parent": "179:0", "diskseq": 12, "media_type": "SD", "dt_path": c.SD_DT_PATH}
    mount = {}
    for path, part, fs, flags in (("/", 3, "squashfs", ("ro",)),
                                  ("/boot", 1, "vfat", ("ro", "nodev", "nosuid", "noexec")),
                                  ("/data", 4, "exfat", ("rw", "nodev", "nosuid", "noexec"))):
        mount[path] = {"part": part, "partuuid": f"{stamp}-{part:02}", "parent": disk["parent"],
                       "diskseq": disk["diskseq"], "dev": f"179:{part}", "fs": fs,
                       "root": "/", "opts": flags}
    return [*args, disk, mount]


def counted(model="retroid-duo", count="3", bumped="2-1"):
    trial, recovery = c._entry_names(model)
    old = trial + "+" + count + ".conf"
    new = trial + "+" + bumped + ".conf"
    return [model, {old: "a" * 64, recovery: "b" * 64}, {new: "a" * 64, recovery: "b" * 64},
            trial + ".conf", "\\loader\\entries\\" + new]


class ContractTests(unittest.TestCase):
    def assertNeverAdmitted(self, result):
        self.assertTrue(result["shape_matches"])
        self.assertFalse(result["ota_admitted"])
        self.assertFalse(result["runtime_admitted"])
        self.assertFalse(result["physical_tested"])

    def test_existing_two_models_and_larger_data(self):
        for model in c.MODELS:
            for sectors in (c.MIN_SECTORS, 62500000):
                with self.subTest(model=model, sectors=sectors):
                    result = c.persistent_geometry(*geometry(model, sectors))
                    self.assertNeverAdmitted(result)
                    self.assertFalse(result["has_two_root_slots"])
                    self.assertEqual(result["data_sectors"], data.planned_layout(sectors)[3][3])
                    self.assertNeverAdmitted(c.external_mounts(*mounts(model, sectors)))

    def test_foreign_model_family_stamp_and_shared_compatible(self):
        for i in (1, 2, 3):
            args = geometry("retroid-duo-lite-plus")
            args[i] = geometry("retroid-duo")[i]
            with self.subTest(field=i), self.assertRaises(ValueError):
                c.persistent_geometry(*args)
        args = geometry(); args[0] = "duolite"
        with self.assertRaises(ValueError): c.persistent_geometry(*args)

    def test_wrong_partition_or_capacity(self):
        for replacement in (c.FIXED_PARTS, c.FIXED_PARTS[:2] + ((0, 0xda, 3125248, 1), data.PARTS[-1]),
                            data.PARTS[:-1] + ((0, 0x07, c.DATA_START-1, 4194304),),
                            ((0, 0xee, 1, c.MIN_SECTORS-1),) + data.PARTS[1:]):
            args = geometry(); args[-1] = replacement
            with self.subTest(parts=replacement), self.assertRaises(ValueError):
                c.persistent_geometry(*args)
        for capacity in (c.MIN_SECTORS-1, 0x100000000, True):
            args = geometry(); args[4] = capacity
            with self.assertRaises(ValueError): c.persistent_geometry(*args)

    def test_mmc_or_wrong_host_and_generation(self):
        for field, value in (("media_type", "MMC"), ("media_type", "UFS"), ("dt_path", "/soc@0/mmc@8800000"),
                             ("diskseq", 0), ("parent", "mmcblk0")):
            args = mounts(); args[-2][field] = value
            with self.subTest(field=field, value=value), self.assertRaises(ValueError):
                c.external_mounts(*args)

    def test_mount_wrong_partition_parent_or_generation(self):
        for path, key, value in (("/", "part", 2), ("/", "partuuid", "42453332-03"),
                                  ("/data", "parent", "179:8"), ("/data", "diskseq", 13),
                                  ("/boot", "dev", "179:3"), ("/data", "dev", "179:0"),
                                  ("/data", "root", "/subdir"), ("/data", "fs", "tmpfs")):
            args = mounts(); args[-1][path][key] = value
            with self.subTest(path=path, field=key, value=value), self.assertRaises(ValueError):
                c.external_mounts(*args)

    def test_mount_incomplete_or_unsafe_flags(self):
        for path, opts in (("/", ("rw",)), ("/boot", ("ro",)), ("/data", ("rw", "nodev", "nosuid")),
                           ("/data", ("ro", "rw", "nodev", "nosuid", "noexec"))):
            args = mounts(); args[-1][path]["opts"] = opts
            with self.subTest(path=path, opts=opts), self.assertRaises(ValueError):
                c.external_mounts(*args)
        args = mounts(); del args[-1]["/boot"]
        with self.assertRaises(ValueError): c.external_mounts(*args)

    def test_counter_one_attempt_and_exhaustion_for_each_model(self):
        for model in c.MODELS:
            for count, bumped in (("3", "2-1"), ("2-1", "1-2"), ("1-2", "0-3")):
                self.assertNeverAdmitted(c.counter_transition(*counted(model, count, bumped)))
            f = counted(model, "1-2", "0-3")
            self.assertNeverAdmitted(c.exhausted_fallback(model, f[2], c._entry_names(model)[1], None))

    def test_rename_failed_even_if_entry_selected(self):
        args = counted(); args[2] = copy.deepcopy(args[1])
        with self.assertRaises(ValueError): c.counter_transition(*args)

    def test_missing_wrong_or_stale_bli(self):
        for field, value in ((3, c._entry_names("retroid-duo-lite-plus")[0] + ".conf"),
                             (4, None), (4, "\\other\\filename.conf"),
                             (4, "\\loader\\entries\\fixture-retroid-duo-trial+3.conf")):
            args = counted(); args[field] = value
            with self.subTest(field=field, value=value), self.assertRaises(ValueError):
                c.counter_transition(*args)

    def test_bad_counter_or_entry_inventory(self):
        for count, bumped in (("0-3", "0-3"), ("04", "3-1"), ("4", "3-1"), ("3", "1-2"),
                              ("3", "2-2"), ("4294967295", "4294967294-1")):
            with self.subTest(count=count, bumped=bumped), self.assertRaises(ValueError):
                c.counter_transition(*counted(count=count, bumped=bumped))
        args = counted(); args[2]["unknown.conf"] = "d" * 64
        with self.assertRaises(ValueError): c.counter_transition(*args)
        args = counted(); args[2][c._entry_names(args[0])[1]] = "c" * 64
        with self.assertRaises(ValueError): c.counter_transition(*args)
        args = counted(); args[2][next(k for k in args[2] if "+" in k)] = "f" * 64
        with self.assertRaises(ValueError): c.counter_transition(*args)

    def test_exhausted_trial_without_recovery_selection_not_admitted(self):
        args = counted(count="1-2", bumped="0-3")
        for selected, count_path in ((args[3], args[4]), (c._entry_names(args[0])[1], args[4])):
            with self.assertRaises(ValueError): c.exhausted_fallback(args[0], args[2], selected, count_path)
        with self.assertRaises(ValueError): c.exhausted_fallback(args[0], args[1], c._entry_names(args[0])[1], None)


if __name__ == "__main__":
    unittest.main()
