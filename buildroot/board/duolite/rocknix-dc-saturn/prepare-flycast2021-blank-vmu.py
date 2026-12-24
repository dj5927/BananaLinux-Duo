#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-or-later
"""Replace only the pinned upstream stale template; never embed removed bytes."""
import hashlib
from pathlib import Path
import sys

p=Path(sys.argv[1])/"core/hw/maple/maple_devs.cpp"
s=p.read_text()
tag="u8 vmu_default[] = {"
if s.count(tag)!=1: raise SystemExit("unexpected upstream VMU initializer")
a=s.index(tag);b=s.index("};",a)+2
if hashlib.sha256(s[a:b].encode()).hexdigest()!="669228c4f9cc3e36e6952fd394fc869c2b530067e4166dafefbafde21e2d7b68":
    raise SystemExit("upstream VMU template differs from the reviewed pin")
s=s[:a]+'#include "banana-blank-vmu.h"'+s[b:]
old="""		uLongf dec_sz = sizeof(flash_data);
		INFO_LOG(MAPLE, "Initializing VMU data...");
		int rv=uncompress(flash_data, &dec_sz, vmu_default, sizeof(vmu_default));

		verify(rv == Z_OK);
		verify(dec_sz == sizeof(flash_data));"""
new="""		INFO_LOG(MAPLE, "Initializing clean VMU data...");
		verify(flycast_banana::blank_vmu(flash_data, sizeof(flash_data)));"""
if s.count(old)!=1: raise SystemExit("unexpected VMU setup source")
s=s.replace(old,new)
if "vmu_default" in s: raise SystemExit("old default VMU still referenced")
p.write_text(s)
