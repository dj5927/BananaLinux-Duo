#!/usr/bin/env python3
"""Record actual linked object and compiler dependency closure without binary content."""
import hashlib
import json
from pathlib import Path
import re
import sys

def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def collect(source, out):
    source=source.resolve()
    expected=set((Path(__file__).resolve().parents[2]/"buildroot/board/duolite/rocknix-dc-saturn/flycast2021-arm64-objects.txt").read_text().splitlines())
    actual=set(str(p.relative_to(source)) for p in source.rglob("*.o"))
    if actual!=expected:
        raise ValueError(f"object set drift: extra={sorted(actual-expected)}, missing={sorted(expected-actual)}")
    used=set()
    for obj in sorted(actual):
        df=source/Path(obj).with_suffix(".d")
        if not df.is_file():
            raise ValueError(f"missing actual dependency list {df}")
        # -MMD emits target and non-system inputs. Source tree paths are
        # simple; reject unexpected escaping rather than omit any header.
        line=df.read_text().replace("\\\n"," ").splitlines()[0]
        target,inputs=line.split(":",1)
        if target.removeprefix("./") != obj or "\\" in inputs:
            raise ValueError(f"unrecognized depfile {df}")
        for item in inputs.split():
            path=(source/item).resolve()
            if not path.is_relative_to(source) or not path.is_file():
                raise ValueError(f"unexpected non-system dependency {item}")
            used.add(str(path.relative_to(source)))
    out.mkdir(exist_ok=True)
    (out/"compiled-objects.txt").write_text("\n".join(sorted(actual))+"\n")
    (out/"used-source.sha256").write_text("".join(f"{digest(source/p)}  {p}\n" for p in sorted(used)))
    (out/"source-closure.json").write_text(json.dumps({"objects":len(actual),"source_inputs":len(used),"system_headers_excluded_by_MMD":True,"license_review_complete":False},indent=2)+"\n")
    print(f"Actual object/dependency closure: {len(actual)} objects, {len(used)} local source files")

if __name__=="__main__":
    collect(Path(sys.argv[1]), Path(sys.argv[2]))
