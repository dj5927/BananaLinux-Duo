"""Check both installed frontend/engine pairs against the five menu keys."""
from pathlib import Path
import hashlib, subprocess
here=Path(__file__).resolve().parent
for family,root,tool,manifest in [
    ('lite','/mnt/g/Duo-Front-raw-cache18/root-Native182.squashfs','run-owner-armsx2','files.sha256'),
    ('shared','sm182/A.sqfs','sm7750/ps2/supervisor.py','shared.sha256')]:
    def read(path):
        return subprocess.check_output(['unsquashfs','-cat',root,path])
    ui=read('usr/bin/banana-ui')
    supervisor=read('usr/libexec/banana/'+tool)
    components=[]
    for line in (here/manifest).read_text().splitlines():
        digest,path=line.split()
        payload=read(path)
        if hashlib.sha256(payload).hexdigest()!=digest:raise ValueError(path)
        components.append(payload)
    engine=components[0]
    for binary in (ui,engine):
        assert binary.startswith(b'\x7fELF') and binary[18:20]==b'\xb7\x00'
        for key in [b'ps2_resolution',b'ee_cycle_rate',b'ee_cycle_skip',b'turbo_speed',b'fast_boot',b'BANANA_GAME_KEY']:
            assert key in binary,(family,key)
    for label in ('내부 해상도','빠른 부팅','EE 사이클 속도','빨리 감기 속도'):
        assert label.encode() in ui,(family,label)
    assert b'BANANA_GAME_KEY' in supervisor
    assert b'PS2: native game settings not saved' in engine
    assert b'/data/banana/rpg-per-game.conf' in engine
    print('PASS',family,'ARM64 UI and engine fields, launcher game key, Korean labels and component hashes')
