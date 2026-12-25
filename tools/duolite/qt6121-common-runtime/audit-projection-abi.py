# SPDX-License-Identifier: MIT
"""Read-only actual Qt provider ABI comparison, never a composition permit.

For every old provider that the new selected runtime would replace, require
its complete externally visible defined dynamic symbol contract (including
GNU symbol versions) to be retained. This is stronger than comparing only
the already known old consumers' imports, and covers later dlsym calls.
For explicitly preserved base providers and the independently reviewed
SDL2 provider, check the reverse subset instead. Re-run against the
actual pre-Qt root including separately approved components, not only
the old sealed target. No provider is copied by this audit.
"""
import argparse
import importlib.util
import json
from pathlib import Path, PurePosixPath
import re
import subprocess

spec = importlib.util.spec_from_file_location("qt_inventory", Path(__file__).with_name("inventory-runtime.py"))
I = importlib.util.module_from_spec(spec); spec.loader.exec_module(I)
A = I.A


def need(ok, msg):
    if not ok: raise ValueError(msg)


def exports(text):
    """Exact GNU readelf ABI entries, ignoring symbol table indices/addresses."""
    out = {}
    for line in text.splitlines():
        fields = line.split()
        if len(fields) < 8 or not re.fullmatch(r"\d+:", fields[0]):
            continue
        _, value, size, sytype, bind, visibility, ndx, name, *_ = fields
        if ndx == "UND" or bind not in ("GLOBAL", "WEAK", "UNIQUE") or visibility not in ("DEFAULT", "PROTECTED"):
            continue
        # The absolute version definition symbols are metadata, not callable
        # or addressable exported contracts on ordinary dynamic consumers.
        if ndx == "ABS" and sytype == "OBJECT" and int(size, 0) == 0:
            continue
        need(bool(name) and not re.search(r"\s", name), "invalid dynamic symbol")
        # Data/TLS sizes matter to consumer ABI. Function sizes/addresses
        # merely describe implementation and may legitimately change.
        entry = (sytype, bind, visibility, int(size, 0) if sytype in ("OBJECT", "TLS", "COMMON") else None)
        need(name not in out or out[name] == entry, "ambiguous export " + name)
        out[name] = entry
    return out


def exported(path):
    return exports(subprocess.check_output(["readelf", "--dyn-syms", "--wide", path], text=True, timeout=60))


def differs(before, after):
    return {"missing": sorted(k for k in before if k not in after),
            "changed": {k: {"before": before[k], "after": after[k]} for k in sorted(before.keys() & after.keys())
                        if before[k] != after[k]}}


def is_aarch64_elf(path):
    with path.open("rb") as f: h = f.read(20)
    return (len(h) == 20 and h[:6] == b"\x7fELF\x02\x01" and
            int.from_bytes(h[18:20], "little") == 183 and int.from_bytes(h[16:18], "little") == 3)


def preserve(rel, row, soname):
    # The raw named-package output is not root-finalized; independent original
    # provider and separately reviewed shared SDL2 always win. The Qt lane
    # never contains a replacement front or daemon.
    names = [PurePosixPath(rel).name, *soname]
    need(not any(n in ("bananafront", "bananad") for n in names), "unrelated runtime component in Qt projection")
    return row["protected_base_provider"] or any(re.fullmatch(r"libSDL2(?:-2\.0)?\.so(?:\.[\w.]+)?", n) for n in names)


def audit(target, ref, proposed):
    target, ref = [p.absolute() for p in (target, ref)]
    need(all(p != Path("/") and p.is_dir() and p.resolve(strict=True) == p for p in (target, ref)) and target != ref,
         "dedicated distinct canonical roots required")
    need(proposed["projection_approved"] is False and proposed["physical_qualified"] is False, "unexpected projection claim")
    paths, elfs = proposed["files"], proposed["elf"]
    excluded={}
    A.discover_plugins(target, excluded_platforms=excluded)
    need(proposed["excluded_qpa_platforms"]==excluded and
         not set(excluded)&set(paths) and not {v["resolved"] for v in excluded.values()}&set(paths),
         "unselected QPA inventory identity or projection drift")
    checked, errors = {}, []
    for rel, info in paths.items():
        need(info["actual"] == I.file_info(target, rel), "proposed actual bytes or metadata drift " + rel)
    for rel, info in sorted(elfs.items()):
        row = paths.get(rel)
        need(row and row["actual"]["kind"] == "regular", "missing exact actual ELF row " + rel)
        new = A.resolve(target, rel)
        need(new == target / rel and is_aarch64_elf(new) and I.elf_info(new) == info, "actual ELF metadata drift " + rel)
        soname = info["soname"]
        need(len(soname) <= 1, "ambiguous SONAME")
        protected = preserve(rel, row, soname)
        candidates = set()
        # An updated version suffix can be new, while the old SONAME alias
        # remains a currently installed provider and must be checked.
        if soname:
            try: candidates.add(A.provider(ref, soname[0]))
            except ValueError as e:
                # Distinguish no alias from ambiguous aliases; never swallow
                # ambiguous actual reference providers.
                hits = set()
                for folder in A.LIBDIRS:
                    try: hits.add(A.resolve(ref, folder + "/" + soname[0]))
                    except FileNotFoundError: pass
                need(not hits, str(e))
        for alias, arow in paths.items():
            if arow["actual"]["kind"] != "symlink": continue
            if A.resolve(target, alias) != new: continue
            try: candidates.add(A.resolve(ref, alias))
            except FileNotFoundError: pass
        try: candidates.add(A.resolve(ref, rel))
        except FileNotFoundError: pass
        if not candidates:
            if protected: errors.append(rel + ": preserved provider missing from reference root")
            checked[rel] = {"action": "preserve-missing" if protected else "new-provider", "actual": row["actual"], "comparisons": []}
            continue
        new_symbols = exported(new)
        comparisons = []
        for old in sorted(candidates):
            need(old.is_file() and is_aarch64_elf(old), "old provider not AArch64 ELF " + str(old))
            old_info = I.elf_info(old)
            need(old_info["soname"] == soname, "SONAME changed at old provider " + str(old.relative_to(ref)))
            old_symbols = exported(old)
            before, after = (new_symbols, old_symbols) if protected else (old_symbols, new_symbols)
            delta = differs(before, after)
            if delta["missing"] or delta["changed"]:
                errors.append(rel + ": ABI delta against " + str(old.relative_to(ref)))
            comparisons.append({"reference":old.relative_to(ref).as_posix(), "reference_bytes": I.file_info(ref, old.relative_to(ref).as_posix()),
                                "reference_export_count":len(old_symbols), "actual_export_count":len(new_symbols), **delta})
        checked[rel] = {"action":"preserve-reference" if protected else "replacement-review", "actual":row["actual"], "comparisons":comparisons}
    return {"scope":"read-only actual Qt provider symbol-version comparison", "source_plan_sha256":proposed["source_plan_sha256"],
            "legal_sha256":proposed["legal_sha256"], "compile_log_sha256":proposed["compile_log_sha256"],
            "reference_root":str(ref), "target_root":str(target), "checked":checked, "errors":errors,
            "static_provider_abi_passed":not errors, "composition_approved":False, "physical_qualified":False}


def main():
    p=argparse.ArgumentParser(description=__doc__)
    for key in ("target", "reference", "inventory", "output"): p.add_argument("--"+key, type=Path, required=True)
    a=p.parse_args()
    try:
        j=audit(a.target,a.reference,json.loads(a.inventory.read_text()))
        j["inventory_sha256"]=A.file_digest(a.inventory)
        with a.output.open("x") as f: f.write(json.dumps(j,sort_keys=True,separators=(",",":"))+"\n")
        print(json.dumps({"providers":len(j["checked"]), "errors":j["errors"], "static_provider_abi_passed":j["static_provider_abi_passed"]}))
        if j["errors"]: p.exit(1)
    except (OSError, ValueError, KeyError, TypeError, subprocess.SubprocessError) as e:
        p.exit(1,"Qt provider ABI audit refused: "+str(e)+"\n")


if __name__ == "__main__": main()

