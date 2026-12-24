#!/usr/bin/env python3
"""Prepare only the pinned SM7750 kernel source and build the two DTBs on request."""
import argparse
from concurrent.futures import ThreadPoolExecutor
from hashlib import file_digest, sha1
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import tempfile
from urllib.parse import quote

HERE = Path(__file__).resolve().parent
LOCK = json.loads((HERE / "kernel-source.lock.json").read_text())
A = LOCK["armada"]
L = LOCK["linux"]
ARCHIVE = f"linux-{L['version']}.tar.xz"
DTBS = tuple(LOCK["dtbs"])
ENV = dict(os.environ, LC_ALL="C", KBUILD_BUILD_USER="bananaos", KBUILD_BUILD_HOST="source-qa")

def run(command, *, cwd=None, capture=False):
    result = subprocess.run(command, cwd=cwd, env=ENV, stdout=subprocess.PIPE if capture else None,
                            stderr=subprocess.STDOUT if capture else None, text=True)
    if result.returncode:
        raise ValueError(f"{' '.join(map(str,command))} exited {result.returncode}\n{result.stdout or ''}")
    return result.stdout or ""

def regular(path):
    return path.resolve() == path.absolute() and path.is_file()

def validate_linux(path):
    if not regular(path):
        raise ValueError("Linux source archive is missing or not a regular canonical file")
    with path.open("rb") as f:
        if file_digest(f,"sha256").hexdigest() != L["sha256"]:
            raise ValueError("Linux source SHA-256 mismatch")

def validate_blob(path, ref):
    if not regular(path) or path.stat().st_size != ref[1]:
        raise ValueError(f"missing source, symbolic link, or wrong byte count: {path}")
    b = path.read_bytes()
    if b"\0" in b or sha1(b"blob %d\0" % len(b) + b).hexdigest() != ref[0]:
        raise ValueError(f"wrong type or revision for pinned Git blob: {path}")

def canonical_dir(path):
    p = path.absolute()
    if p.resolve() != p or not p.is_dir():
        raise ValueError(f"expected independent canonical directory: {path}")
    return p

def donor_dir(cache):
    return cache / ("armada-" + A["commit"])

def existing_source(cache):
    cache = canonical_dir(cache)
    archive = cache / ARCHIVE
    validate_linux(archive)
    donor = canonical_dir(donor_dir(cache))
    for rel, ref in A["files"].items():
        validate_blob(donor / rel, ref)
    if (donor / "BASE.env").read_text().strip() != "VERSION=" + L["version"]:
        raise ValueError("Armada kernel base pin disagrees with Linux tarball")
    return archive, donor

def fetch_one(path, url, verify):
    if os.path.lexists(path):
        verify(path)
        return
    path.parent.mkdir(parents=True,exist_ok=True)
    canonical_dir(path.parent)
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as f:
        tmp = Path(f.name)
    try:
        run(["curl","--proto","=https","--proto-redir","=https","--fail","--silent","--show-error",
             "--location","--retry","2","--connect-timeout","15","--max-time","300",
             "--output",str(tmp),url], capture=True)
        verify(tmp)
        os.replace(tmp,path)
    finally:
        tmp.unlink(missing_ok=True)

def fetch(cache, jobs):
    cache = canonical_dir(cache)
    fetch_one(cache / ARCHIVE, L["url"], validate_linux)
    donor = donor_dir(cache)
    origin = f"https://raw.githubusercontent.com/{A['repository']}/{A['commit']}/packages/kernel/"
    def one(e):
        rel, ref = e
        fetch_one(donor / rel, origin + quote(rel,safe="/"), lambda p: validate_blob(p,ref))
    with ThreadPoolExecutor(max_workers=jobs) as pool:
        list(pool.map(one, A["files"].items()))
    existing_source(cache)
    print(f"Verified Linux archive and {len(A['files'])} pinned Armada kernel text files.",flush=True)

def series(donor):
    s = [(l.partition("#")[0]).strip() for l in (donor/"patches/series").read_text().splitlines()]
    names = [n for n in s if n]
    locked = {n.removeprefix("patches/") for n in A["files"] if n.startswith("patches/") and n!="patches/series"}
    if len(names) != A["series_count"] or len(set(names)) != len(names) or set(names) != locked:
        raise ValueError("kernel series order data is incomplete, duplicated, or includes unlocked files")
    if not all(re.fullmatch(r"[A-Za-z0-9_.+-]+\.patch",n) for n in names):
        raise ValueError("unexpected kernel patch path")
    return names

def apply_one(root, patch):
    c = ["patch","-p1","--batch","--forward","-F0","--no-backup-if-mismatch","-i",str(patch)]
    expected = len(re.findall(rb"^@@ ",patch.read_bytes(),re.M))
    if not expected:
        raise ValueError(f"no unified-diff hunks in {patch.name}")
    verbose = run(c+["--dry-run","--verbose"],cwd=root,capture=True)
    actual = len(re.findall(r"^Hunk #[0-9]+.*succeeded",verbose,re.M))
    # git-format-patch mail version trailers are reported as trailing garbage.
    # Count every diff hunk independently; match the pinned donor preflight.
    if actual != expected:
        raise ValueError(f"{patch.name}: {actual}/{expected} parsed hunks\n{verbose}")
    run(c+["--quiet"],cwd=root,capture=True)

def prepare(cache, target):
    archive, donor = existing_source(cache)
    target = target.absolute()
    canonical_dir(target.parent)
    if os.path.lexists(target):
        raise ValueError("kernel source output already exists; prepare always starts from a fresh tree")
    names = series(donor)
    with tempfile.TemporaryDirectory(prefix=".sm7750-source-", dir=target.parent) as d:
        tmp = Path(d)
        run(["tar","-xf",str(archive),"-C",str(tmp),"--no-same-owner"])
        root = tmp / ("linux-" + L["version"])
        if not (root/"COPYING").is_file() or not (root/"Makefile").is_file():
            raise ValueError("pinned Linux archive did not produce a Linux source tree")
        for i, name in enumerate(names,1):
            apply_one(root, donor/"patches"/name)
            if i % 50 == 0 or i == len(names):
                print(f"Applied {i}/{len(names)} exact Armada patches",flush=True)
        qcom = root/"arch/arm64/boot/dts/qcom"
        with (qcom/"Makefile").open("a",encoding="ascii") as out:
            out.write("\n# BananaOS SM7750 source qualification, exact Armada donor DTBs\n")
            for dtb in DTBS:
                name = Path(dtb).name
                dts = name.removesuffix(".dtb") + ".dts"
                if (qcom/dts).exists():
                    raise ValueError(f"unexpected upstream collision with {dts}")
                shutil.copyfile(donor/"dts"/dts,qcom/dts)
                out.write("dtb-$(CONFIG_ARCH_QCOM) += " + name + "\n")
        # Keep toolchain-independent policy and provenance as Buildroot-compatible
        # Kconfig fragment; no archive/image/OTA code is enabled.
        config = donor/"config/armada-kernel.config.overrides"
        def clean(l):
            return l.partition("#")[0].rstrip() if re.match(r"^\s*CONFIG_[A-Z0-9_]+=",l) else l
        (root/".banana-sm7750-kconfig").write_text("\n".join(map(clean,config.read_text().splitlines()))+"\n")
        (root/".banana-sm7750-source").write_text(f"linux_sha256={L['sha256']}\narmada={A['commit']}\npatches={len(names)}\n")
        root.rename(target)
    print(f"Prepared {target} (kernel source only)",flush=True)

def source_tree(source):
    source = canonical_dir(source)
    stamp = f"linux_sha256={L['sha256']}\narmada={A['commit']}\npatches={A['series_count']}\n"
    if not regular(source/".banana-sm7750-source") or (source/".banana-sm7750-source").read_text() != stamp:
        raise ValueError("source tree is not the prepared SM7750 tree")
    return source

def buildroot_archive(cache, output):
    output = output.absolute()
    canonical_dir(output.parent)
    if os.path.lexists(output) or not output.name.endswith(".tar.xz"):
        raise ValueError("archive must be a new .tar.xz file")
    # Always prepare from the verified pristine cache. Do not archive an
    # arbitrary work tree or a previously compiled tree.
    with tempfile.TemporaryDirectory(prefix=".sm7750-tar-",dir=output.parent) as d:
        d = Path(d)
        name = f"linux-{L['version']}-sm7750-ace4239"
        source = d/name
        prepare(cache,source)
        tar = d/"source.tar"
        run(["tar","--sort=name","--format=gnu","--mtime=@0","--owner=0","--group=0","--numeric-owner",
             "-cf",str(tar),"-C",str(d),name])
        run(["xz","--threads=1","-6",str(tar)])
        (d/"source.tar.xz").rename(output)
    with output.open("rb") as f:
        print(f"{file_digest(f,'sha256').hexdigest()}  {output.name}",flush=True)

def compile_dtbs(source, out, cross, jobs):
    source = source_tree(source)
    out = out.absolute()
    canonical_dir(out.parent)
    if os.path.lexists(out):
        raise ValueError("DTB build output already exists; use a fresh build directory")
    out.mkdir()
    make = ["make","-C",str(source),"O="+str(out),"ARCH=arm64","CROSS_COMPILE="+cross,f"-j{jobs}"]
    run(make+["defconfig"])
    frag = source/".banana-sm7750-kconfig"
    merge = run(["sh",str(source/"scripts/kconfig/merge_config.sh"),"-m",".config",str(frag)],cwd=out,capture=True)
    (out/"kconfig-merge.log").write_text(merge)
    run(make+["olddefconfig"])
    result = set((out/".config").read_text().splitlines())
    requested = {line for line in frag.read_text().splitlines()
                 if re.match(r"^(CONFIG_[A-Z0-9_]+=|# CONFIG_[A-Z0-9_]+ is not set$)",line)}
    absent = sorted(requested - result)
    if absent:
        raise ValueError(f"Armada Kconfig choices rejected by dependencies: {absent}")
    run(make+list(DTBS))
    for dtb in DTBS:
        built = out/"arch/arm64/boot/dts"/dtb
        if built.stat().st_size <= 40 or built.read_bytes()[:4] != bytes.fromhex("d00dfeed"):
            raise ValueError(f"invalid compiled DTB {dtb}")
        print(built,flush=True)

def positive_jobs(n):
    x = int(n)
    if not 1 <= x <= 32:
        raise argparse.ArgumentTypeError("jobs must be in 1..32")
    return x

def main():
    p = argparse.ArgumentParser(description=__doc__)
    sub = p.add_subparsers(dest="mode",required=True)
    for mode in ("fetch","prepare","archive"):
        a = sub.add_parser(mode)
        a.add_argument("cache",type=Path,help="existing dedicated local source cache")
        if mode=="fetch":
            a.add_argument("--jobs",type=positive_jobs,default=8)
        else:
            a.add_argument("target",type=Path,help="new kernel source output directory")
    a = sub.add_parser("dtbs")
    a.add_argument("source",type=Path)
    a.add_argument("output",type=Path)
    a.add_argument("--cross-compile",required=True,help="native ARM64: empty; otherwise ARM64 toolchain prefix")
    a.add_argument("--jobs",type=positive_jobs,default=4)
    a = p.parse_args()
    os.umask(0o022)
    try:
        if a.mode=="fetch": fetch(a.cache,a.jobs)
        elif a.mode=="prepare": prepare(a.cache,a.target)
        elif a.mode=="archive": buildroot_archive(a.cache,a.target)
        else: compile_dtbs(a.source,a.output,a.cross_compile,a.jobs)
    except (ValueError,OSError) as e:
        p.exit(1,str(e)+"\n")

if __name__ == "__main__":
    main()
