#!/usr/bin/env python3
"""Verify the generated locale archive, not the host's C.UTF-8."""
from pathlib import Path
import os
import re
import subprocess
import sys

root=Path(sys.argv[1]).resolve(strict=True)
localedef=Path(sys.argv[2]).resolve(strict=True)
archive=root/"usr/lib/locale/locale-archive"
if root==Path("/") or archive.is_symlink() or not archive.is_file() or not 4096<=archive.stat().st_size<=16<<20:
    raise SystemExit("Missing or invalid staged C.UTF-8 locale archive")
if archive.resolve()!=archive:
    raise SystemExit("Locale archive is not in canonical staged root")
try:
    result=subprocess.run([str(localedef),"--prefix="+str(root),"--list-archive"],
                          env={"PATH":os.defpath,"LC_ALL":"C"},text=True,capture_output=True,check=True,timeout=10)
except subprocess.SubprocessError as error:
    raise SystemExit("Cannot read staged glibc locale archive: "+str(error))
if not any(re.fullmatch(r"C\.(?:utf8|UTF-8)",line.strip()) for line in result.stdout.splitlines()):
    raise SystemExit("Target has no generated C.UTF-8 locale")
print(f"Duo staged locale: C.UTF-8 ({archive.stat().st_size} bytes)")
