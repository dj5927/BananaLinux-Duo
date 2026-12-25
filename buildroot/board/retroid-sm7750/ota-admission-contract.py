#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Offline-only predicates for SM7750 persistence and future OTA evidence.

No runtime installation, live device or efivar reads, marker generation, slot
selection, or writes. Matching fixture shapes never confer device admission.
"""
import re


MODELS = {
    "retroid-duo": ("retroid-duo-rgds-v1", "42453331",
                    b"retroidpocket,duo\0qcom,eliza\0"),
    "retroid-duo-lite-plus": ("retroid-duo-lite-plus-rgds-v1", "42453332",
                              b"retroidpocket,duo-lite-plus\0retroidpocket,duo\0qcom,eliza\0"),
}
OPENABL_SOURCE = "ae7dad0eec1cbd568f270e95b6ce401527e868c9"
SD_DT_PATH = "/soc@0/mmc@8804000"
FIXED_PARTS = ((0x80, 0x0c, 2048, 1026048),
               (0, 0xda, 1028096, 2097152),
               (0, 0xda, 3125248, 4194304))
DATA_START = 7319552
MIN_SECTORS = DATA_START + 4194304
HASH = re.compile(r"[0-9a-f]{64}\Z")
MAJOR_MINOR = re.compile(r"(?:0|[1-9][0-9]{0,9}):(?:0|[1-9][0-9]{0,9})\Z")


def need(ok, message):
    if not ok:
        raise ValueError(message)


def _shape_only(model, check):
    return {"scope": "offline predicate; not a physical receipt", "model": model,
            "family": MODELS[model][0], "check": check, "shape_matches": True,
            "runtime_admitted": False, "ota_admitted": False,
            "physical_tested": False}


def persistent_geometry(model, family, stamp, compatible, sectors, parts):
    """Check exact existing single-root/p4 prototype, NOT a two-slot layout.

    parts are the four raw MBR (boot flag, type, start, length) tuples in
    partition order. A larger explicit planned blank-card capacity may have
    p4 end aligned down by <=2047 sectors; no existing volume is resized.
    """
    need(model in MODELS, "unknown SM7750 model")
    need((family, stamp, compatible) == MODELS[model], "cross-model family/stamp/DT")
    need(type(sectors) is int and MIN_SECTORS <= sectors <= 0xffffffff,
         "unsupported MBR card capacity")
    need(type(parts) is tuple and len(parts) == 4 and
         all(type(p) is tuple and len(p) == 4 and all(type(n) is int for n in p)
             for p in parts), "invalid partition roster")
    data = (0, 0x07, DATA_START, (sectors // 2048) * 2048 - DATA_START)
    need(parts == FIXED_PARTS + (data,), "unexpected p1/p2/p3/p4 geometry")
    result = _shape_only(model, "persistent-single-root-geometry")
    result.update({"root_partuuid": stamp + "-03", "data_partuuid": stamp + "-04",
                   "has_two_root_slots": False, "data_start_lba": data[2],
                   "data_sectors": data[3]})
    return result


def external_mounts(model, family, stamp, compatible, sectors, parts, disk, mounts):
    """Check a *future* normalized observation of the current p4 profile.

    Disk metadata must come from the validated sysfs SD parent and FDT host;
    the device pair/sequence observations must come from each live mount's
    resolved ancestry, not a guessed block name or PARTUUID. This function
    only validates values supplied by tests; collection/trust is separate.
    """
    persistent_geometry(model, family, stamp, compatible, sectors, parts)
    need(set(disk) == {"parent", "diskseq", "media_type", "dt_path"}, "invalid disk roster")
    parent, seq = disk["parent"], disk["diskseq"]
    need(isinstance(parent, str) and MAJOR_MINOR.fullmatch(parent) and
         type(seq) is int and 0 < seq <= 0xffffffffffffffff and
         disk["media_type"] == "SD" and disk["dt_path"] == SD_DT_PATH,
         "not the observed board external SD host/parent")
    required = {"/": (3, "squashfs", {"ro"}, {"rw"}),
                "/boot": (1, "vfat", {"ro", "nodev", "nosuid", "noexec"}, {"rw"}),
                "/data": (4, "exfat", {"rw", "nodev", "nosuid", "noexec"}, {"ro"})}
    need(set(mounts) == set(required), "missing/ambiguous mount roster")
    block_numbers = {parent}
    for path, (part, fs, yes, no) in required.items():
        item = mounts[path]
        need(set(item) == {"part", "partuuid", "dev", "parent", "diskseq", "fs", "root", "opts"},
             "invalid mount observation")
        dev = item["dev"]
        need(type(item["part"]) is int and item["part"] == part and
             item["partuuid"] == f"{stamp}-{part:02}" and
             isinstance(dev, str) and MAJOR_MINOR.fullmatch(dev) and dev not in block_numbers and
             item["parent"] == parent and type(item["diskseq"]) is int and item["diskseq"] == seq,
             "wrong partition/device/parent/disk generation")
        block_numbers.add(dev)
        opts = item["opts"]
        need(type(opts) is tuple and len(opts) == len(set(opts)) and
             item["fs"] == fs and item["root"] == "/" and yes <= set(opts) and not no & set(opts),
             "wrong filesystem, mount root or flags")
    return _shape_only(model, "persistent-single-root-mount-shape")


def _entry_names(model):
    # Offline witness fixture identifiers only, NEVER real release entry names.
    need(model in MODELS, "unknown SM7750 model")
    prefix = "fixture-" + model
    return prefix + "-trial", prefix + "-recovery.conf"


def counter_transition(model, before, after, selected, count_path):
    """Check observed counted-file rename only, not automatic rollback itself.

    before/after are exact entry filename -> content SHA-256 inventories on
    the SAME already-validated external ESP. A missing EFI CountPath, unchanged
    counted filename, alias, foreign entry, altered body or recovery is rejected.
    These input values are not trusted live measurements and no token is produced.
    """
    trial, recovery = _entry_names(model)
    need(type(before) is dict and type(after) is dict and len(before) == len(after) == 2 and
         recovery in before and recovery in after, "missing independent recovery entry")
    need(all(isinstance(v, str) and HASH.fullmatch(v) for d in (before, after) for v in d.values()),
         "missing exact entry content digest")
    need(before[recovery] == after[recovery], "recovery entry changed")
    names = set(before) - {recovery}
    old = next(iter(names))
    hit = re.fullmatch(re.escape(trial) + r"\+([1-9][0-9]{0,8})(?:-(0|[1-9][0-9]{0,8}))?\.conf", old)
    need(hit is not None, "no canonical non-exhausted counted trial entry")
    left, done = int(hit[1]), int(hit[2] or "0")
    # Admit a small reviewed retry budget, rather than arbitrary loader counters.
    need(1 <= left + done <= 3, "outside three-attempt fixture budget")
    renamed = f"{trial}+{left - 1}-{done + 1}.conf"
    need(set(after) == {recovery, renamed} and after[renamed] == before[old] and
         after[renamed] != after[recovery], "missing decrement or altered/aliased entry bodies")
    need(selected == trial + ".conf" and count_path == "\\loader\\entries\\" + renamed,
         "missing/mismatched current OpenABL BLI selection and count path")
    return _shape_only(model, "counted-rename-shape")


def exhausted_fallback(model, final_entries, selected, count_path):
    """Witness shape for a subsequent boot selecting uncounted recovery.

    Does not prove recovery's root booted, or persistence during power loss.
    Require cold-boot CountPath absence and exactly one exhausted trial entry.
    """
    trial, recovery = _entry_names(model)
    need(type(final_entries) is dict and len(final_entries) == 2 and recovery in final_entries,
         "missing independent recovery entry")
    exhausted = next(iter(set(final_entries) - {recovery}))
    need(re.fullmatch(re.escape(trial) + r"\+0-[1-3]\.conf", exhausted) and
         all(isinstance(v, str) and HASH.fullmatch(v) for v in final_entries.values()) and
         final_entries[recovery] != final_entries[exhausted], "trial not exhausted or recovery alias")
    need(selected == recovery and count_path is None, "recovery not uniquely observed after cold boot")
    return _shape_only(model, "exhausted-fallback-shape")


def rollback_sequence(model, family, stamp, compatible, card, esp, initial, boots):
    """Join the isolated rename predicates into a single offline trace.

    A completed trial boot supplies the next cold boot's entry inventory.
    The final independent recovery observation must preserve that inventory.
    Card and ESP are opaque fixture identifiers, not proofs of provenance.
    """
    trial, recovery = _entry_names(model)
    need((family, stamp, compatible) == MODELS[model], "wrong target identity")
    need(all(type(x) is str and HASH.fullmatch(x) for x in (card, esp))
         and card != esp, "invalid card or ESP fixture identity")
    need(type(boots) is list and 2 <= len(boots) <= 4, "wrong boot count")
    budget = len(boots) - 1
    need(type(initial) is dict and set(initial) == {recovery, f"{trial}+{budget}.conf"},
         "initial trial budget mismatch")
    previous = initial
    seen = set()
    for index, boot in enumerate(boots):
        need(type(boot) is dict and set(boot) ==
             {"card", "esp", "boot_id", "before", "after", "selected", "count_path"},
             "incomplete or ambiguous boot record")
        need((boot["card"], boot["esp"]) == (card, esp), "changed storage")
        uid = boot["boot_id"]
        need(type(uid) is str and HASH.fullmatch(uid) and uid not in seen, "reused boot")
        seen.add(uid)
        need(type(boot["before"]) is dict and boot["before"] == previous,
             "entry set did not survive reboot")
        after = boot["after"]
        if index < budget:
            counter_transition(model, previous, after, boot["selected"], boot["count_path"])
        else:
            need(after == previous, "changed exhausted inventory")
            exhausted_fallback(model, after, boot["selected"], boot["count_path"])
        previous = after
    return _shape_only(model, "cold-boot-rollback-sequence")
