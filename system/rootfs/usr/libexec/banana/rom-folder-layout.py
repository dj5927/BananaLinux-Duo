#!/usr/bin/python3
"""Add missing admitted ROM folders, never remove, rename or follow symlinks."""
from pathlib import Path, PurePosixPath
import argparse
import os
import re
import stat
import sys

SECTION = re.compile(r"^\[([A-Za-z0-9_.-]+)\]$")


def routes(text):
    current = None
    values = {}
    for line in text.splitlines():
        line=line.strip()
        s=SECTION.fullmatch(line)
        if s:
            if current and values.get("run"):
                yield current, values.get("folder",current)
            current=s[1].lower();values={}
        elif line.startswith("["):
            # Malformed section never contributes a subdirectory.
            if current and values.get("run"):
                yield current,values.get("folder",current)
            current=None;values={}
        elif current and "=" in line and not line.startswith(("#",";")):
            k,v=(x.strip() for x in line.split("=",1))
            if k in ("run","folder"):
                values[k]=v
    if current and values.get("run"):
        yield current,values.get("folder",current)


def safe_relative(name):
    if not name or name.startswith("/") or "\\" in name or any(ord(x)<32 or ord(x)==127 for x in name):
        return None
    p=PurePosixPath(name)
    if str(p)!=name or not p.parts or any(x in (".","..") or len(os.fsencode(x))>255 for x in p.parts):
        return None
    return p.parts


def add(root, folders, category="roms"):
    # Operate relative to directory descriptors to avoid escaping through
    # an existing card symlink or a directory changed between check/open.
    ODIR=os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW
    for a in (*reversed(root.parents),root):
        if not stat.S_ISDIR(a.lstat().st_mode):
            raise ValueError("unsafe data root "+str(a))
    fd=os.open(root,ODIR)
    errors=[]
    try:
        try:os.mkdir(category,dir_fd=fd)
        except FileExistsError:pass
        romfd=os.open(category,ODIR,dir_fd=fd)
        try:
            for name in folders:
                parts=safe_relative(name)
                if parts is None:continue
                child=os.dup(romfd)
                try:
                    for part in parts:
                        try:os.mkdir(part,dir_fd=child)
                        except FileExistsError:pass
                        nxt=os.open(part,ODIR,dir_fd=child)
                        os.close(child);child=nxt
                except OSError:
                    errors.append(name) # an existing regular file/symlink is never replaced
                finally:os.close(child)
        finally:os.close(romfd)
    finally:os.close(fd)
    return errors


def layout(root, registry, merged=None):
    # Always retain the immutable admitted stock directory even when the
    # card explicitly uses a custom relative folder for that same system.
    entries=list(routes(registry))
    if merged is not None:entries.extend(routes(merged))
    errors=add(root,dict.fromkeys(folder for _,folder in entries))
    systems={system for system,_ in entries}
    bios=[name for name in ("ps2","saturn") if name in systems]
    if bios:
        errors.extend("bios/"+name for name in add(root,bios,"bios"))
    return errors


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("root",type=Path);p.add_argument("registry",type=Path);p.add_argument("--merged",type=Path)
    a=p.parse_args()
    try:
        if a.root!=a.root.resolve(strict=True) or a.root==Path("/"):
            raise ValueError("canonical data root required")
        errors=layout(a.root,a.registry.read_text(),a.merged.read_text() if a.merged else None)
        if errors:print("ROM folders left intact (unsafe or non-directory): "+", ".join(errors),file=sys.stderr)
    except (OSError,ValueError) as e:
        print("ROM layout: "+str(e),file=sys.stderr);sys.exit(1)
