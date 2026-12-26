"""Read-only comparison of installed menu and launcher handoff contracts."""
import hashlib, subprocess
from pathlib import Path
cache=Path('/mnt/g/Duo-Front-raw-cache18')
for family,old,new,path,pin in [
    ('lite',cache/'root-Ready143.squashfs',cache/'root-Release145.squashfs','run-owner-armsx2','e31f1ba30d263d8cf72f86d1e6b3a84d0e294e1e15091f37d1f37199467e9926'),
    ('shared','sm144/A.sqfs','sm146/A.sqfs','sm7750/ps2/supervisor.py','5a40bc117d9659f153d003a56cf9555d010f39f37ac40b33428bb8fb7463bd1e')]:
    def read(root,member):
        return subprocess.check_output(['unsquashfs','-cat',root,member])
    ui=read(new,'usr/bin/banana-ui')
    assert hashlib.sha256(ui).hexdigest()==pin
    assert ui[0:4]==b'\x7fELF' and ui[18:20]==b'\xb7\x00'
    assert b'BANANA_SA_CAPS_V1:quit,save,load,fast' in ui
    for hint in ['게임 준비 중   ↑↓ 이동   B 취소','Starting game   Up/Down move   B cancel']:
        assert hint.encode() in ui
    member='usr/libexec/banana/'+path
    assert read(old,member)==read(new,member)
    print('PASS',family,'ARM64 UI, controller admission, Korean and English hints, unchanged launcher')
