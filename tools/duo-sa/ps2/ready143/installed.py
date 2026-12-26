"""Read-only comparison of installed menu and launcher handoff contracts."""
import hashlib, subprocess
from pathlib import Path
cache=Path('/mnt/g/Duo-Front-raw-cache18')
for family,old,new,path,pin in [
    ('lite',cache/'root-Entry142.squashfs',cache/'root-Ready143.squashfs','run-owner-armsx2','6a544418cd4685a20c889dedb978c9c82d7367edacfbfd3c83c6ef2f0dc97a46'),
    ('shared','sm139/A.sqfs','sm144/A.sqfs','sm7750/ps2/supervisor.py','42ebc3d8efa4fb42aab5163f4f7e5a3d9829c39742c2e6d3d5600a61bc4b09b1')]:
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
