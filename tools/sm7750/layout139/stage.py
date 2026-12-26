from pathlib import Path
import hashlib
import sys

root, output = map(Path,sys.argv[1:])
source = Path(__file__).with_name("face139.py").read_bytes()
for system, digest, anchor, var in [
    ("psp","86068fd210b014aace4acb67793dc46955261d3f7218c9dcd35b96d342c828bd","                child,control=launch(","env"),
    ("ps2","451b115a745eb8f3f92d86c795a6f732a2ca73dbc722601383416d671f83f945","            ee.update(profile)","ee"),
]:
    base=Path("usr/libexec/banana/sm7750")/system
    path=root/base/"supervisor.py"
    if hashlib.sha256(path.read_bytes()).hexdigest()!=digest:
        raise ValueError(system)
    code=path.read_text()
    if code.count(anchor)!=1 or (root/base/"face139.py").exists():
        raise ValueError("wrong supervisor version")
    indent=anchor[:len(anchor)-len(anchor.lstrip())]
    code=code.replace(anchor,indent+"import face139\n"+indent+
                      f'face139.configure({var},board,DATA/"banana/settings.conf")\n'+anchor)
    compile(code,str(path),"exec")
    dst=output/base
    dst.mkdir(parents=True)
    (dst/"face139.py").write_bytes(source)
    (dst/"supervisor.py").write_text(code)
    (dst/"supervisor.py").chmod(path.stat().st_mode & 0o777)
