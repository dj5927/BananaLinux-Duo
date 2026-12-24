#!/usr/bin/env python3
"""Restrict only the immutable Lite menu's renderer choices."""
import sys
from pathlib import Path
p=Path(sys.argv[1])
rows=[]
found=set()
for line in p.read_text().splitlines():
    cols=line.split("\t")
    if cols[0]=="swanstation_GPU_Renderer":
        if len(cols)!=6: raise ValueError("bad Swan renderer schema")
        cols[1],cols[3],cols[4],cols[5]="Software","Software only on this private candidate.","Software","Software"
        found.add(cols[0])
    if cols[0]=="swanstation_GPU_ResolutionScale":
        if len(cols)!=6: raise ValueError("bad Swan scale schema")
        cols[1],cols[3],cols[4],cols[5]="1","Software renderer uses native resolution.","1","1x"
        found.add(cols[0])
    rows.append("\t".join(cols))
if found!={"swanstation_GPU_Renderer","swanstation_GPU_ResolutionScale"}:
    raise ValueError("missing Swan software-only schema")
p.write_text("\n".join(rows)+"\n")
