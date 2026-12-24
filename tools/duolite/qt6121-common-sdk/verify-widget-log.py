#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Check actual software Wayland client proof, not metadata or unload notices."""
import argparse
import re
from pathlib import Path

MARKER = ("DUOLITE_QT6_WAYLAND_OK qpa=wayland xdg_surface=exposed widget_pixels=48 "
          "qt=6.12.1 modules=gui-private,concurrent,dbus,multimedia "
          "compositor_readback=not_tested drm=not_tested")
PLUGIN = re.compile(r'^qt\.core\.library: "/usr/lib/qt6/plugins/platforms/libqwayland\.so" loaded library[ \t]*$')
CONFIG = re.compile(r'^\[[0-9.]+\] \{[^{}]+\} xdg_surface[@#][0-9]+\.configure\([0-9]+\)$')
ATTACH = re.compile(r'wl_surface[@#]([0-9]+)\.attach\(wl_buffer[@#][0-9]+, [-0-9]+, [-0-9]+\)')
COMMIT = re.compile(r'wl_surface[@#]([0-9]+)\.commit\(\)')

def verify(text):
    rows = text.splitlines()
    if rows.count(MARKER) != 1:
        raise ValueError("missing/ambiguous exact Qt ARM widget result")
    end = rows.index(MARKER)
    before = rows[:end]
    loads = [i for i,l in enumerate(before) if PLUGIN.fullmatch(l)]
    if len(loads) != 1:
        raise ValueError("missing/ambiguous actual Qt Wayland QPA load")
    configured = False
    attached = set()
    for line in before[loads[0]+1:]:
        if CONFIG.fullmatch(line):
            configured = True
        a = ATTACH.search(line)
        if configured and a:
            attached.add(a[1])
        c = COMMIT.search(line)
        if configured and c and c[1] in attached:
            return True
    raise ValueError("no configured xdg surface with buffer attach/commit")

if __name__ == "__main__":
    p=argparse.ArgumentParser()
    p.add_argument("log",type=Path)
    a=p.parse_args()
    if not a.log.is_file() or a.log.stat().st_size>8*1024*1024:
        p.exit(1,"missing/oversized log")
    try:verify(a.log.read_text())
    except (OSError,ValueError) as err:p.exit(1,str(err)+"\n")
    print("QT6121_SOFTWARE_WAYLAND_RUNTIME_OK qemu=arm64 compositor_readback=not_tested drm=no")
