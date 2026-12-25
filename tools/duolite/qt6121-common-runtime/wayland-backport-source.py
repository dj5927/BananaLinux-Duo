# SPDX-License-Identifier: MIT
"""Verify exact official Wayland 1.25 + protocol 1.49 release bytes, no build.

Mesa 26.3.1 requires protocol XML 1.49 when Wayland EGL/WSI is selected.
Upstream protocol 1.49 in turn requires scanner 1.25. This specific backport
does not admit any other changed archive or imply public distribution rights.
"""
import argparse
import hashlib
import json
from pathlib import Path
import tarfile


SCOPE = "exact official Wayland scanner/protocol source backport observation only"
RELEASES = {
    "wayland/wayland-1.25.0.tar.xz": {
        "version": "1.25.0", "packages": ["host-wayland", "wayland"],
        "url": "https://gitlab.freedesktop.org/wayland/wayland/-/releases/1.25.0/downloads/wayland-1.25.0.tar.xz",
        "announcement": "https://www.mail-archive.com/wayland-devel@lists.freedesktop.org/msg44063.html",
        "sha256": "c065f040afdff3177680600f249727e41a1afc22fccf27222f15f5306faa1f03",
        "sha512": "20ae71ecc8b6d61b3e111171260911469cc7c3470048629db28eb4115415124e5a9392e1d9be84adb324cf1a29e557ae8e033e17c51fbab2fc80d9c6b9aad82c",
        "prior_key": "wayland/wayland-1.24.0.tar.xz",
        "prior_sha256": "82892487a01ad67b334eca83b54317a7c86a03a89cfadacfef5211f11a5d0536",
        "license": "MIT", "copying_sha256": "6eefcb023622a463168a5c20add95fd24a38c7482622a9254a23b99b7c153061",
        "copying_bytes": 1340,
    },
    "wayland-protocols/wayland-protocols-1.49.tar.xz": {
        "version": "1.49", "packages": ["wayland-protocols"],
        "url": "https://gitlab.freedesktop.org/wayland/wayland-protocols/-/releases/1.49/downloads/wayland-protocols-1.49.tar.xz",
        "announcement": "https://www.mail-archive.com/wayland-devel@lists.freedesktop.org/msg44296.html",
        "sha256": "ec4c8f74942d6dff7ace8b4ce4764f0ef9ff618a935d974ea77edee2ad240b14",
        "sha512": "c6f58586c4e3046fb545f31959eb662426ddf94cab627a136bec905c3a1c75087ed2850d49e44964241a9158a3559ad02607647a19fb5f1c1fb254160b04806c",
        "prior_key": "wayland-protocols/wayland-protocols-1.45.tar.xz",
        "prior_sha256": "4d2b2a9e3e099d017dc8107bf1c334d27bb87d9e4aff19a0c8d856d17cd41ef0",
        "license": "MIT", "copying_sha256": "f1a2b233e8a9a71c40f4aa885be08a0842ac85bb8588703c1dd7e6e6502e3124",
        "copying_bytes": 1502,
    },
}


def need(ok, msg):
    if not ok: raise ValueError(msg)


def sha(f, alg="sha256"):
    need(f.is_file() and not f.is_symlink() and f.resolve() == f.absolute(), "ordinary exact source archive/receipt required")
    with f.open("rb") as stream: return hashlib.file_digest(stream,alg).hexdigest()


def copying(f):
    base = f.name.removesuffix(".tar.xz")
    with tarfile.open(f, "r:xz") as a:
        members = [i for i in a if i.name == base + "/COPYING"]
        need(len(members) == 1 and members[0].isreg() and 0 < members[0].size < 8192, "missing exact release COPYING")
        return a.extractfile(members[0]).read()


def observation(current, prior):
    need(current.resolve(strict=True) == current.absolute() and prior.resolve(strict=True) == prior.absolute() and current != prior,
         "separate actual source archive caches required")
    rows = {}
    for key,v in RELEASES.items():
        now, old = current / key, prior / v["prior_key"]
        need(sha(now) == v["sha256"] and sha(now, "sha512") == v["sha512"] and sha(old) == v["prior_sha256"],
             "actual upstream/backport source archive hash differs")
        notice, old_notice = copying(now), copying(old)
        need(notice == old_notice and len(notice) == v["copying_bytes"] and hashlib.sha256(notice).hexdigest() == v["copying_sha256"],
             "actual upstream COPYING was not identical to prior pinned source")
        rows[key] = {**v, "actual_archive_bytes": now.stat().st_size, "copying_unchanged_actual": True}
    return {"scope": SCOPE, "required_scanner_version": "1.25.0", "archives": rows,
            "compile_approved": False, "distribution_approved": False}


def reviewed(path):
    sha(path)
    o = json.loads(path.read_text())
    need(set(o) == {"scope", "required_scanner_version", "archives", "compile_approved", "distribution_approved"} and
         o["scope"] == SCOPE and o["required_scanner_version"] == "1.25.0" and
         o["compile_approved"] is False and o["distribution_approved"] is False and set(o["archives"]) == set(RELEASES),
         "wrong exact backport observation scope")
    for key, v in RELEASES.items():
        row = o["archives"][key]
        need(all(row.get(k) == x for k,x in v.items()) and set(row) == set(v) | {"actual_archive_bytes", "copying_unchanged_actual"} and
             type(row["actual_archive_bytes"]) is int and 0 < row["actual_archive_bytes"] < 2*1024**2 and
             row["copying_unchanged_actual"] is True, "wrong exact official backport archive/notice identity")
    return o


def match(receipt, name, version, key, digest, uris):
    if not receipt or key not in RELEASES: return False
    row = receipt["archives"][key]
    return name in row["packages"] and version == row["version"] and digest == row["sha256"] and uris == ["https+" + row["url"].rsplit("/",1)[0]]


if __name__ == "__main__":
    a=argparse.ArgumentParser(description=__doc__)
    for n in ("current-cache","prior-cache","output"): a.add_argument("--"+n,type=Path,required=True)
    try:
        x=a.parse_args();o=observation(x.current_cache,x.prior_cache)
        with x.output.open("x") as f: f.write(json.dumps(o,sort_keys=True,separators=(",",":"))+"\n")
        print("Actual exact official archive SHA256/SHA512 and identical COPYING verified",sha(x.output))
    except (OSError, ValueError, KeyError, TypeError, tarfile.TarError) as e:
        a.exit(1,"Wayland backport source observation refused: "+str(e)+"\n")
