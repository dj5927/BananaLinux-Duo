#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-or-later
"""Generate the optional HLE fallback font from licensed preferred BDF source."""
import hashlib
from pathlib import Path
import re
import shutil
import sys

SOURCE = Path(__file__).resolve().parent / "neep-source"
if not SOURCE.is_dir():
    SOURCE = Path(__file__).resolve().parent
BDF = "neep-iso8859-1-12x24-bold.bdf"
HASHES = {
    BDF: "b15e432d26ce5485f0fb7afc1792c85338a45bc716ff5bde35474709d2fd767a",
    "README.jmk": "3ef3073bd3f8b1d0528d395fce55c368da0aaacaf0e13a01bbce3aa4e16c2e1d",
}
OLD = "6b7c24a82b02b90a5bf28cc1f71e89c435af5401d915ff7054bff602925b09c6"
# Exactly the existing 97 slots: overbar, printable ASCII minus space,
# yen and no-break space. Do not invent the missing Japanese glyph table.
CODES = [175, *range(33, 127), 165, 160]

def sha(data):
    return hashlib.sha256(data).hexdigest()

def glyphs(bdf):
    if "FONTBOUNDINGBOX 12 24 0 -5" not in bdf:
        raise ValueError("unexpected glyph geometry")
    result = {}
    for item in re.findall(r"STARTCHAR .*?\nENDCHAR", bdf, re.S):
        code = int(re.search(r"\nENCODING (\d+)", item)[1])
        rows = re.search(r"\nBITMAP\n(.*?)\nENDCHAR", item, re.S)[1].splitlines()
        if "\nBBX 12 24 0 -5\n" not in item or len(rows) != 24 or any(not re.fullmatch(r"[0-9A-Fa-f]{4}", x) or int(x, 16) & 15 for x in rows):
            raise ValueError(f"bad BDF glyph {code}")
        if code in result:
            raise ValueError(f"duplicate glyph {code}")
        # BDF rows are byte padded, but Dreamcast stores the 12-bit
        # rows tightly packed MSB first: 12*24/8 = 36 bytes.
        result[code] = int("".join(f"{int(x,16)>>4:03x}" for x in rows),16).to_bytes(36,"big")
    if len(result) != 256:
        raise ValueError("unexpected glyph count")
    return result

def generate(src):
    reios=src / "core/reios"
    target=reios / "font.h"
    if sha(target.read_bytes()) != OLD:
        raise ValueError("wrong upstream font revision")
    for name,digest in HASHES.items():
        if sha((SOURCE/name).read_bytes()) != digest:
            raise ValueError("wrong preferred font source")
    g=glyphs((SOURCE/BDF).read_text(encoding="ascii"))
    if any(not any(g[x]) for x in CODES[:-1]) or any(g[160]):
        raise ValueError("unexpected empty glyph")
    generated=["// SPDX-License-Identifier: GPL-2.0-or-later",
               "// Neep Bold copyright 1998 Jim Knoble.",
               "// Generated from exact original 12x24 BDF; source and notice in banana-neep-source.",
               "static unsigned char builtin_font[] = {"]
    for code in CODES:
        generated.append("    "+", ".join(f"0x{b:02x}" for b in g[code])+f", // U+{code:04X}")
    generated.append("};")
    target.write_text("\n".join(generated)+"\n",encoding="ascii")
    preferred=reios/"banana-neep-source"
    preferred.mkdir()
    for name in HASHES:
        shutil.copyfile(SOURCE/name, preferred/name)
    # Full core GPLv2 text is preserved in LICENSE; author README provides
    # GPL-2.0-or-later grant, source distribution condition and attribution.
    shutil.copyfile(Path(__file__), preferred/"prepare-flycast2021-neep.py")
    print("Generated 3492 bytes, 97 original BDF glyphs; SHA256",sha(b"".join(g[x] for x in CODES)))
if __name__=="__main__":
    if len(sys.argv)!=2:
        raise SystemExit("usage: prepare-flycast2021-neep.py SOURCE_ROOT")
    generate(Path(sys.argv[1]))
