from pathlib import Path
import hashlib,sys
p=Path(sys.argv[1])/'sa-owner-controls.h'
if hashlib.sha256(p.read_bytes()).hexdigest()!='18cbee5627f4b8119c2e4cb06fc0a7256e5379569a46f27e54f73104ef3ef347':raise ValueError(p)
s=p.read_text()
old='if(system=="psp") return Exit|Menu;'
assert s.count(old)==1
p.write_text(s.replace(old,'if(system=="psp") return Exit|Save|Load|Menu|Fast;'))
