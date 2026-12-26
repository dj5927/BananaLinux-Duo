"""Independent release-candidate readers. Never accept arbitrary command paths."""
from pathlib import Path
import sys,runpy

tools=Path(__file__).resolve().parents[2]
if sys.argv[1]=='sm':
    verify=runpy.run_path(str(tools/'sm7750/audio/pair120/read-image.py'))['verify']
    pins=(
        ('A',437342208,'f61563754c27b8b0e9cfb74d7c1264bdab1838599e1c419058bd40d9cf3e3d22'),
        ('B',436764672,'b805e266f93c11dc832efb3c09c05be26f6aa2a1c1fc26d9dfffd48f1ea9b258'),
    )
    verify(Path(sys.argv[2]),pins)
    print('PASS compressed Lab122 with A122 and B121, root digests, padding and gzip CRC')
elif sys.argv[1]=='lite':
    check=runpy.run_path(str(tools/'duo-sa/ps2/reconnect121/read-lite.py'))['check']
    check(*map(Path,sys.argv[2:]))
else:
    raise ValueError('unknown family')
