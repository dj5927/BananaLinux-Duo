#!/usr/bin/env python3
"""Independent synthetic mount identity, save safety, and rollback tests for Duo Lite."""
import importlib.util
import json
import os
from pathlib import Path
import tarfile
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[2]
HELPER = ROOT / "system/rootfs/usr/libexec/banana/userdata-backup.py"
PRUNER = ROOT / "buildroot/board/duolite/prune-donor-storage.py"


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    obj = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(obj)
    return obj


m = load("userdata", HELPER)


class Lite(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory(prefix="duolite-userdata-")
        self.addCleanup(tmp.cleanup)
        self.home = Path(tmp.name)
        self.board = self.home / "board"
        self.disk = self.home / "mock/mmcblk0"
        self.data = self.home / "data"
        configs = dict(DATA=self.data, RUN=self.home / "run", MEDIA=self.home / "foreign-data",
                       TOOLS=self.home / "tools", BOARD=self.board, VERSION=self.home / "version",
                       MOUNTINFO=self.home / "mountinfo", SYS_BLOCK=self.home / "dev-block")
        for key, path in configs.items():
            patcher = patch.object(m, key, path)
            patcher.start()
            self.addCleanup(patcher.stop)
            if key in ("DATA", "RUN", "TOOLS", "SYS_BLOCK", "MEDIA"):
                path.mkdir(parents=True)
        self.write(m.BOARD, "duolite\n")
        self.write(m.VERSION, "0.8.0.41-duo-alpha.5\n")
        self.write(m.TOOLS / "duolite-sd-profile", "#!/bin/sh\necho a\n")
        (m.TOOLS / "duolite-sd-profile").chmod(0o755)
        self.write(self.disk / "device/type", "SD\n")
        self.write(self.disk / "device/cid", "mock-cid\n")
        self.write(self.disk / "diskseq", "9\n")
        self.write(self.disk / "dev", "179:0\n")
        self.write(self.disk / "mmcblk0p2/partition", "2\n")
        self.write(self.disk / "mmcblk0p3/partition", "3\n")
        self.write(self.disk / "mmcblk0p4/partition", "4\n")
        self.write(self.disk / "mmcblk0p4/uevent", "PARTNAME=banana-data\n")
        for number in (2, 3, 4):
            (m.SYS_BLOCK / f"179:{number}").symlink_to(self.disk / f"mmcblk0p{number}")
        self.make_mounts()
        self.write(m.DATA / "banana/settings.conf", "theme=custom")
        self.write(m.DATA / "banana/themes/한글/theme.json", '{"name":"내 테마"}')
        self.write(m.DATA / "banana/themes/한글/top.png", "fake")
        self.write(m.DATA / "retroarch/config/core.cfg", "old opt")
        self.write(m.DATA / "home/.config/app/preferences.ini", "old cfg")
        self.write(m.DATA / "banana/backlight", "75")
        self.arch = m.DATA / "banana/backups/settings/latest.tar.gz"
        self.prev = self.arch.with_name("previous.tar.gz")

    @staticmethod
    def write(path, content):
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content)

    def make_mounts(self, options="rw", p=4, root=2, mount_id=6, extra=""):
        self.write(m.MOUNTINFO,
                   f"5 0 179:{root} / / ro,relatime - squashfs /dev/mmcblk0p{root} ro\n"
                   f"{mount_id} 5 179:{p} / {m.DATA} {options},noatime - exfat /dev/mmcblk0p{p} {options}\n"
                   + extra)

    def run_job(self, name):
        m.main(["probe", name])
        self.assertTrue((m.RUN / "userdata-status").read_text().startswith("ready "))
        token = (m.RUN / "userdata-token").read_text().strip()
        m.main(["run", name, token])
        self.assertEqual((m.RUN / "userdata-status").read_text(), f"done {name}\n")

    def test_real_helper_same_card_and_exact_settings_no_media(self):
        for key in ("roms/nds/a.nds", "bios/a.bin", "saves/nds/a.sav", "states/a.state",
                    "banana/backups/unrelated.conf", "banana/themes/한글/.thumbs/cache.png",
                    "banana/themes/한글/runtime/prefs.json", "banana/easyemu/runtime/config.ini",
                    "banana/easyemu/userdata/psp/config/ppsspp/PSP/SAVEDATA/Test/settings.ini",
                    "banana/easyemu/userdata/dreamcast/data/flash.cfg",
                    "banana/DuckStation/MEMCARDS/save.json", "drastic/BACKUP/save.ini",
                    "banana/LOGS/data.cfg", "banana/UPDATES/patch.ini",
                    "home/.local/share/game/save.json", "home/.config/app/SAVES/slot.json"):
            self.write(m.DATA / key, "do not copy")
        (m.DATA / "banana/link.conf").symlink_to(m.DATA / "banana/settings.conf")
        self.run_job("backup")
        files = set(m.read_archive(self.arch)["files"])
        self.assertEqual(files, {
            "banana/settings.conf", "banana/themes/한글/theme.json", "banana/themes/한글/top.png",
            "retroarch/config/core.cfg", "home/.config/app/preferences.ini", "banana/backlight"})
        self.assertFalse((m.MEDIA / "banana").exists())
        self.assertFalse(self.prev.exists())
        self.assertEqual((m.DATA / "saves/nds/a.sav").read_text(), "do not copy")

    def test_restore_staged_reboot_apply_rotation_retains_unknown_files(self):
        self.run_job("backup")
        old = self.arch.read_bytes()
        self.write(m.DATA / "banana/settings.conf", "next settings")
        self.run_job("backup")
        self.assertEqual(self.prev.read_bytes(), old)
        self.write(m.DATA / "banana/settings.conf", "running settings")
        self.write(m.DATA / "banana/untouched.conf", "custom extra")
        self.run_job("restore")
        self.assertEqual((m.DATA / "banana/settings.conf").read_text(), "running settings")
        self.assertTrue(m.pending_dir().is_dir())
        m.main(["apply-pending"])
        self.assertEqual((m.DATA / "banana/settings.conf").read_text(), "next settings")
        self.assertEqual((m.DATA / "banana/untouched.conf").read_text(), "custom extra")
        self.assertFalse(m.pending_dir().exists())

    def test_legacy_schema1_rotation_and_restore_preserve_old_archive(self):
        raw = b"legacy settings"
        import hashlib
        from io import BytesIO
        self.arch.parent.mkdir(parents=True)
        manifest = dict(schema=1, board="duolite", created="old", version="old",
                        files={"banana/settings.conf": dict(size=len(raw), sha256=hashlib.sha256(raw).hexdigest())})
        with tarfile.open(self.arch, "w:gz") as archive:
            for name, payload in (("manifest.json", json.dumps(manifest).encode()), ("data/banana/settings.conf", raw)):
                entry = tarfile.TarInfo(name); entry.size = len(payload)
                archive.addfile(entry, BytesIO(payload))
        legacy = self.arch.read_bytes()
        self.run_job("restore")
        m.main(["apply-pending"])
        self.assertEqual((m.DATA / "banana/settings.conf").read_bytes(), raw)
        self.run_job("backup")
        self.assertEqual(self.prev.read_bytes(), legacy)

    def test_pending_restore_follows_same_card_across_reboot_not_another_card(self):
        self.run_job("backup")
        self.write(m.DATA / "banana/settings.conf", "current")
        self.run_job("restore")
        self.make_mounts(root=3, mount_id=55)
        self.write(self.disk / "diskseq", "400\n")
        self.write(self.disk / "device/cid", "another-mock-cid\n")
        with self.assertRaisesRegex(RuntimeError, "different boot SD"):
            m.main(["apply-pending"])
        self.assertEqual((m.DATA / "banana/settings.conf").read_text(), "current")
        self.assertTrue(m.pending_dir().is_dir())
        self.write(self.disk / "device/cid", "mock-cid\n")
        m.main(["apply-pending"])
        self.assertEqual((m.DATA / "banana/settings.conf").read_text(), "theme=custom")

    def test_wrong_partition_rw_card_mount_alias_and_stale_plan(self):
        for kwargs in ({"options":"ro"}, {"p":3}, {"root":4}, {"extra":f"7 6 0:7 / {m.DATA}/x rw - tmpfs tmpfs rw\n"}):
            self.make_mounts(**kwargs)
            with self.assertRaises(RuntimeError):
                m.sd_identity(verify_profile=True)
        self.make_mounts()
        m.main(["probe", "backup"])
        stale = (m.RUN / "userdata-token").read_text().strip()
        self.make_mounts(mount_id=44)
        with self.assertRaisesRegex(RuntimeError, "confirmation expired"):
            m.main(["run", "backup", stale])
        self.assertFalse(self.arch.exists())

    def test_reject_symlink_destination_foreign_archive_or_corrupt_old_copy(self):
        self.run_job("backup")
        self.write(self.prev, "previous bytes")
        self.arch.write_bytes(b"corrupt old")
        newest, previous = self.arch.read_bytes(), self.prev.read_bytes()
        with self.assertRaises(tarfile.TarError):
            self.run_job("backup")
        self.assertEqual((self.arch.read_bytes(), self.prev.read_bytes()), (newest, previous))
        self.arch.unlink()
        self.arch.symlink_to(m.DATA / "banana/settings.conf")
        with self.assertRaisesRegex(RuntimeError, "Symbolic links"):
            self.run_job("backup")
        self.assertTrue(self.arch.is_symlink())
        self.assertEqual(self.prev.read_bytes(), previous)
        self.arch.unlink()
        self.prev.unlink()
        self.run_job("backup")
        self.board.write_text("rgds\n")
        self.write(m.TOOLS / "emmc-media", "MAP='roms:roms saves:saves'\n")
        with self.assertRaisesRegex(RuntimeError, "not for this handheld model"):
            m.read_archive(self.arch)

    def test_atomic_rotation_failure_before_latest_retains_both_old_archives(self):
        self.run_job("backup")
        self.write(m.DATA / "banana/settings.conf", "second")
        self.run_job("backup")
        older = self.arch.read_bytes(), self.prev.read_bytes()
        replace = os.replace
        def fail(src, dst):
            if Path(dst) == self.arch:
                raise OSError("fixture interrupted commit")
            return replace(src, dst)
        with patch.object(os, "replace", side_effect=fail), self.assertRaises(OSError):
            self.run_job("backup")
        self.assertEqual((self.arch.read_bytes(), self.prev.read_bytes()), older)
        self.assertEqual(sorted(p.name for p in self.arch.parent.iterdir()), ["latest.tar.gz", "previous.tar.gz"])

    def test_atomic_rotation_failure_after_latest_keeps_recoverable_old_bytes(self):
        self.run_job("backup")
        self.write(m.DATA / "banana/settings.conf", "second")
        self.run_job("backup")
        older = self.arch.read_bytes(), self.prev.read_bytes()
        self.write(m.DATA / "banana/settings.conf", "third")
        replace = os.replace
        def fail(src, dst):
            if Path(dst) == self.prev:
                raise OSError("fixture interrupted previous commit")
            return replace(src, dst)
        with patch.object(os, "replace", side_effect=fail), self.assertRaises(OSError):
            self.run_job("backup")
        m.read_archive(self.arch)
        self.assertEqual(self.prev.read_bytes(), older[1])
        preserved, = self.arch.parent.glob("previous-preserved-*.tar.gz")
        self.assertEqual(preserved.read_bytes(), older[0])

    def test_pending_restore_rollback_with_same_partition(self):
        self.run_job("backup")
        self.write(m.DATA / "banana/settings.conf", "untouched new")
        self.write(m.DATA / "retroarch/config/core.cfg", "new cfg")
        self.run_job("restore")
        old = m.copy_atomic
        def fail_once(src, dst):
            if "/files/" in str(src) and str(dst).endswith("core.cfg"):
                raise OSError("fixture interrupted restore")
            return old(src, dst)
        with patch.object(m, "copy_atomic", side_effect=fail_once):
            with self.assertRaisesRegex(RuntimeError, "Previous settings were restored"):
                m.main(["apply-pending"])
        self.assertEqual((m.DATA / "banana/settings.conf").read_text(), "untouched new")
        self.assertEqual((m.DATA / "retroarch/config/core.cfg").read_text(), "new cfg")

    def test_lite_prune_preserves_only_exact_shared_backup_pair(self):
        p = load("pruner", PRUNER)
        target = self.home / "target/usr/libexec/banana"
        for helper in ("update", "userdata-backup", "userdata-backup.py", "userdata-backup-rgds",
                       "emmc-media", "emmc-install", "sd-format", "boot-guard"):
            self.write(target / helper, "fixture")
        p.prune(self.home / "target")
        self.assertEqual(sorted(p.name for p in target.iterdir()),
                         ["update", "userdata-backup", "userdata-backup.py"])


if __name__ == "__main__":
    unittest.main()
