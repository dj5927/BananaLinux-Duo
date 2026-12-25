"""Apply the reviewed PS50 dashboard to a disposable Lab54 source copy."""
import hashlib
import os
from pathlib import Path
import sys
import tempfile

PINS = {'lite': {'lite-options.h': '14a8dbe3ac3f61356f922407bba9464167fe019610fa03edbc702c10931092a6',
          'main.cpp': '5138c51b8a829d5c8dd921bc580d32a23d745a92af9d57232d125c19b9bc90b0',
          'sa-owner-controls.h': '18cbee5627f4b8119c2e4cb06fc0a7256e5379569a46f27e54f73104ef3ef347',
          'settings.h': '921eb9099bdd9b04e959b060e632c2b9e8f5119883c5518f746b70e3361c98aa',
          'settings_gamepanel.cpp': 'e3c0c592dee9f73675f30c0d1221692fe5c2a9762127badcba258a49840b8a18'},
 'out': {'lite-options.h': '14a8dbe3ac3f61356f922407bba9464167fe019610fa03edbc702c10931092a6',
         'main.cpp': '3194e0c08ee1eb35b0b24d20a3659191cdcc90e9d4cedd3c6221326f24b68538',
         'sa-owner-controls.h': '18cbee5627f4b8119c2e4cb06fc0a7256e5379569a46f27e54f73104ef3ef347',
         'settings.h': 'ef01f44a50910ef945161f9466ea902c281289b16aff3766da09049dae0c9d2f',
         'settings_gamepanel.cpp': 'e3c0c592dee9f73675f30c0d1221692fe5c2a9762127badcba258a49840b8a18',
         'sm7750-game-caps.h': 'daae4e19beca6bc620ec970ae66fc51c65c759b3c9c878e3150bbda5530bb96c',
         'sound.cpp': '4a650ec3881f6841955a5e1781c86d64ae0ca260fd0b0193ba412684371a1fe6'},
 'sm': {'main.cpp': '1263d5ba63ccd7e60a64c3e4373fc7566ffd5ed4ca571f84c66756b2c63c5cba',
        'settings.h': '63d6a9e4610dd4d1827e256584d782ee284b526f29cf7d7f923f2f9f5a8db7e5',
        'settings_gamepanel.cpp': '4287f6c8bdba6829342132be2582f3bf2f2a404925d02d5626d50904c10d3a15',
        'sm7750-game-caps.h': 'daae4e19beca6bc620ec970ae66fc51c65c759b3c9c878e3150bbda5530bb96c',
        'sound.cpp': '4a650ec3881f6841955a5e1781c86d64ae0ca260fd0b0193ba412684371a1fe6'}}

def check(root, group):
    for name, expected in PINS[group].items():
        path = root / name
        if path.is_symlink() or hashlib.sha256(path.read_bytes()).hexdigest() != expected:
            raise SystemExit(f"unexpected {group} input {path}")

if len(sys.argv) != 3:
    raise SystemExit("usage: stage.py SM_UI_COPY LITE_UI")
dst, src = (Path(arg).resolve() / "src" for arg in sys.argv[1:])
if dst.is_symlink() or dst.samefile(src):
    raise SystemExit("use a separate SM source copy")
check(dst, "sm")
check(src, "lite")
changes = {}
for name in PINS["lite"]:
    path = dst / name
    if name not in PINS["sm"] and (path.exists() or path.is_symlink()):
        raise SystemExit(f"unexpected existing {path}")
    changes[name] = (path if name in ("main.cpp", "settings.h") else src / name).read_text()

def transplant(file, start, end):
    a = (src / file).read_text()
    b = changes[file]
    i = a.index(start)
    j = a.index(end, i)
    changes[file] = b.replace(end, a[i:j] + end)


transplant('settings.h','bool ownerSaturnPauseRequested()', 'bool rpgPauseRequested()')
transplant('settings.h','void gameOwnerExitOnly(', '// Only the dual PSP route')
transplant('settings.h','bool gOwnerExitOnly=false;', 'double gPortStart=')
a=(src/'main.cpp').read_text()
block=a[a.index('        else if(op=="owner-dashboard-check")'):a.index('        else if (op == "fork-standalone-style-check")',a.index('owner-dashboard-check'))]
p=dst/'main.cpp'
s=p.read_text()
i=s.index('\t\telse if (op == "gshot")')
changes['main.cpp'] = s[:i] + block + s[i:]

for name, content in changes.items():
    if hashlib.sha256(content.encode()).hexdigest() != PINS["out"][name]:
        raise SystemExit(f"unexpected port output {name}")
for name, content in changes.items():
    with tempfile.NamedTemporaryFile(dir=dst, delete=False) as tmp:
        tmp.write(content.encode())
    os.chmod(tmp.name, 0o644)
    os.replace(tmp.name, dst / name)
check(dst, "out")
