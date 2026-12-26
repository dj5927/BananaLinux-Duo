"""Independent release-candidate readers. Never accept arbitrary command paths."""
from pathlib import Path
import sys,runpy

tools=Path(__file__).resolve().parents[2]
if sys.argv[1]=='sm':
    verify=runpy.run_path(str(tools/'sm7750/audio/pair120/read-image.py'))['verify']
    pins=(
        ('A',437342208,'4006393f286a093eb325bfccbced72f20cdd086f3ebd4133424436c8dfa810d5'),
        ('B',437342208,'f61563754c27b8b0e9cfb74d7c1264bdab1838599e1c419058bd40d9cf3e3d22'),
    )
    verify(Path(sys.argv[2]),pins)
    print('PASS compressed Lab123 with A123 and B122, root digests, padding and gzip CRC')
elif sys.argv[1]=='lite':
    check=runpy.run_path(str(tools/'duo-sa/ps2/reconnect121/read-lite.py'))['check']
    check(*map(Path,sys.argv[2:]))
else:
    raise ValueError('unknown family')
