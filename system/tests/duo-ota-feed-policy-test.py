#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Regular-file-only fixtures for clean public feed and model/check guards."""
import copy
import json
import runpy
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
HELPER = ROOT / "system/rootfs/usr/libexec/banana/duo-ota-feed-policy"
POLICY = runpy.run_path(str(HELPER))
RELEASES = POLICY["RELEASES"]
PREFIX = "banana-duolite-rgds-"
CHECKSUM = "SHA256SUMS-duolite-rgds.txt"
CURRENT = "0.8.0.41-beta3"
NEXT = "0.8.0.41-beta4"


def release(version=NEXT):
    tag = "v" + version
    names = [PREFIX + version + ".update.tar", CHECKSUM]
    return {"tag_name": tag, "draft": False, "prerelease": True,
            "body": "Release notes\nstate=forged\r\nurl=https://other.invalid/\x00end",
            "assets": [{"name": n, "state": "uploaded", "size": 100,
                        "browser_download_url": RELEASES + tag + "/" + n} for n in names]}


class Feed(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(prefix="duo-public-feed-")
        self.d = Path(self.tmp.name)
        self.feed = self.d / "feed.json"
        self.check = self.d / "check.txt"

    def tearDown(self):
        self.tmp.cleanup()

    def install(self, entries):
        self.feed.write_text(json.dumps(entries), encoding="utf-8")

    def selected(self, entries, board="duolite", current=CURRENT, pre="on"):
        return POLICY["select"](entries, board, current, pre)

    def invoke(self, *args, board="duolite"):
        return subprocess.run([sys.executable, str(HELPER), str(self.feed),
                               "--board", board, *args], capture_output=True, text=True)

    def write_check(self, **changes):
        fields = {"board": "duolite", "current": CURRENT, "prerelease_setting": "on",
                  "channel": "github", **self.selected([release()])}
        fields.update(changes)
        self.check.write_text("".join(k + "=" + v + "\n" for k, v in fields.items()),
                              encoding="utf-8")

    def validate_check(self):
        return self.invoke("--current", CURRENT, "--prerelease", "on", "--selection", str(self.check))

    def test_select_current_project_and_sanitize_notes(self):
        fields = self.selected([release(), release("0.8.0.41-duo-alpha.12")])
        self.assertEqual(fields["state"], "newer")
        self.assertEqual(fields["latest"], NEXT)
        self.assertEqual(fields["file"], PREFIX + NEXT + ".update.tar")
        self.assertEqual(fields["url"], RELEASES + "v" + NEXT + "/" + fields["file"])
        self.assertEqual(fields["sums"], RELEASES + "v" + NEXT + "/" + CHECKSUM)
        self.assertNotIn("\n", fields["notes"])
        self.assertNotIn("\r", fields["notes"])
        self.assertNotIn("\x00", fields["notes"])

    def test_rgds_compact_index(self):
        item = release("0.8.0.41")
        item["prerelease"] = False
        expected = self.selected([item], pre="off")
        for asset in item["assets"]:
            del asset["state"], asset["name"]
        self.assertEqual(self.selected([item], pre="off"), expected)
        for bad in ("https://elsewhere.invalid/v0.8.0.41/", RELEASES+"v0.8.0.40/"):
            copied = json.loads(json.dumps(item))
            a = copied["assets"][0]
            a["browser_download_url"] = bad + expected["file"]
            self.assertEqual(self.selected([copied]), {"state": "none"})
        item["assets"][0]["state"] = "uploaded"
        self.assertEqual(self.selected([item]), {"state": "none"})

    def test_rgds_stable_and_beta(self):
        stable = release("0.8.0.41")
        self.assertEqual(self.selected([stable]), {"state": "none"})
        stable["prerelease"] = False
        entries = [release("0.8.0.42-beta1"), stable, release("0.8.0.41-beta10")]
        self.assertEqual(self.selected(entries, pre="off")["latest"], "0.8.0.41")
        self.assertEqual(self.selected(entries, pre="off")["prerelease"], "0")
        self.assertEqual(self.selected(entries)["latest"], "0.8.0.42-beta1")
        self.assertEqual(self.selected(entries[1:])["latest"], "0.8.0.41")
        self.assertEqual(self.selected(entries[1:], current="0.8.0.41"), {"state": "current"})

    def test_versions_and_prerelease_setting(self):
        self.assertEqual(self.selected([release()], current=NEXT), {"state": "current"})
        self.assertEqual(self.selected([release()], current="0.8.0.41-duo-beta.4"), {"state": "current"})
        self.assertEqual(self.selected([release()], pre="off"), {"state": "none"})
        for version in ("0.8.0.41-beta0", "0.8.0.41-", "0.8.0.41-beta.4", "v0.8.0.41-beta4"):
            self.assertEqual(self.selected([release(version)]), {"state": "none"})

    def test_reject_old_repo_cross_tag_and_url_suffix(self):
        for replacement in (
                "https://github.com/dj5927/BananaLinux-DuoLite/releases/download/v" + NEXT + "/" + CHECKSUM,
                RELEASES + "v" + CURRENT + "/" + CHECKSUM,
                RELEASES + "v" + NEXT + "/" + CHECKSUM + "?forged=1",
                RELEASES + "v" + NEXT + "/../" + CHECKSUM):
            candidate = release()
            candidate["assets"][1]["browser_download_url"] = replacement
            self.assertEqual(self.selected([candidate]), {"state": "none"})

    def test_reject_duplicate_assets_source_only_and_drafts(self):
        for change in (
            lambda r: r["assets"].append(copy.deepcopy(r["assets"][0])),
            lambda r: r["assets"].pop(),
            lambda r: r.update(draft=True),
            lambda r: r.update(prerelease=False),
            lambda r: r["assets"][0].update(state="starter"),
            lambda r: r["assets"][0].update(size=True),
            lambda r: r["assets"][0].update(size=POLICY["MAX_ARCHIVE"] + 1),
            lambda r: r["assets"][0].update(size=0),
            lambda r: r["assets"][0].update(name="banana-retroid-duo-rgds-" + NEXT + ".update.tar"),
        ):
            candidate = release()
            change(candidate)
            self.assertEqual(self.selected([candidate]), {"state": "none"})

    def test_reject_ambiguous_release_tags(self):
        self.assertEqual(self.selected([release(), release()]), {"state": "none"})
        self.assertEqual(self.selected([release(), release("0.8.0.41-duo-beta.4")]), {"state": "none"})

    def test_invalid_and_duplicate_json(self):
        for malformed in ("[{ invalid }]", "{}", "[1]", '[{"assets":[null]}]',
                          '[{"tag_name":"v1","tag_name":"v2","assets":[]}]',
                          '[{"anything":NaN,"assets":[]}]'):
            self.feed.write_text(malformed, encoding="utf-8")
            self.assertNotEqual(self.invoke("--validate").returncode, 0, malformed)
        self.install([])
        self.assertEqual(self.invoke("--validate").returncode, 0)

    def test_symlink_input_rejected(self):
        self.install([release()])
        original = self.d / "original.json"
        self.feed.rename(original)
        self.feed.symlink_to(original)
        self.assertNotEqual(self.invoke("--validate").returncode, 0)

    def test_check_exact_context_and_emits_validated_fields(self):
        self.install([release()])
        self.write_check()
        result = self.validate_check()
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("file=" + PREFIX + NEXT + ".update.tar\n", result.stdout)
        self.assertIn("sums=" + RELEASES + "v" + NEXT + "/" + CHECKSUM + "\n", result.stdout)
        self.write_check(state="error", last_state="newer")
        self.assertEqual(self.validate_check().returncode, 0)
        for change in (
            {"board": "duo"}, {"board": "duolite-plus"}, {"current": "0.8.0.41-beta2"},
            {"prerelease_setting": "off"}, {"channel": "beta"}, {"tag": "v" + CURRENT},
            {"latest": CURRENT}, {"size": "101"}, {"prerelease": "0"},
            {"state": "current"}, {"file": "../anything.tar"},
            {"sums": RELEASES + "v" + CURRENT + "/" + CHECKSUM},
            {"url": "https://github.com/dj5927/BananaLinux-DuoLite/releases/download/v" + NEXT + "/" + PREFIX + NEXT + ".update.tar"},
        ):
            self.write_check(**change)
            result = self.validate_check()
            self.assertNotEqual(result.returncode, 0, change)
            self.assertEqual(result.stdout, "")

    def test_duplicate_check_refused_without_output(self):
        self.install([release()])
        self.write_check()
        with self.check.open("a", encoding="utf-8") as stream:
            stream.write("file=foreign\n")
        result = self.validate_check()
        self.assertNotEqual(result.returncode, 0)
        self.assertFalse(result.stdout)

    def test_checksum_exact_single_asset_and_bounded_input(self):
        asset = PREFIX + NEXT + ".update.tar"
        digest = "A" * 64
        def invoke(body, name=asset, board="duolite"):
            return subprocess.run([sys.executable, str(HELPER), "--board", board, "--checksum-for", name],
                                  input=body.encode("ascii"), capture_output=True)
        for delimiter in ("  ", " *"):
            result = invoke(digest + delimiter + asset + "\n")
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertEqual(result.stdout.strip(), digest.lower().encode())
        for invalid in (
                digest + "  " + asset + "\n" + digest + "  " + asset + "\n",
                "Z"*64 + "  " + asset + "\n", digest[:63] + "  " + asset + "\n",
                digest + "  ./"+asset+"\n", digest + "  " + PREFIX + CURRENT + ".update.tar\n",
                " "*20000, digest + "  " + asset + " forged\n"):
            result = invoke(invalid)
            self.assertNotEqual(result.returncode, 0, invalid[:100])
            self.assertFalse(result.stdout)
        self.assertNotEqual(invoke(digest + "  " + asset + "\n", board="duo").returncode, 0)
        self.assertNotEqual(invoke(digest + "  " + asset + "\n", board="duolite-plus").returncode, 0)

    def test_models_have_disjoint_identity_and_sm_selection_refuses(self):
        identities = []
        self.install([release()])
        for board in ("duolite", "duo", "duolite-plus"):
            contract = subprocess.run([sys.executable, str(HELPER), "--board", board, "--contract"],
                                      capture_output=True, text=True, check=True)
            model = json.loads(contract.stdout)
            identities.append((model["family"], model["device_tree"]))
            self.assertFalse(model["runtime_enabled"])
            if board != "duolite":
                self.assertFalse(model["selection_supported"])
                self.assertEqual(model["current_mbr_stamp"], "42453331" if board == "duo" else "42453332")
                self.assertNotEqual(self.invoke("--validate", board=board).returncode, 0)
                self.assertNotEqual(self.invoke("--current", CURRENT, "--prerelease", "on", board=board).returncode, 0)
        self.assertEqual(len(set(f for f, _ in identities)), 3)
        self.assertEqual(len(set(d for _, d in identities)), 3)


if __name__ == "__main__":
    unittest.main(verbosity=2)
