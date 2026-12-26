"""Offline check of the installed shared session as uid 1000 with synthetic sysfs."""
import json
import os
from pathlib import Path
import runpy
import sys
import tempfile

root = Path(sys.argv[1]).resolve(strict=True)
base = root/'usr/libexec/banana/sm7750'
launcher = (base/'beta3-owner-test-session.py').read_text()
compile(launcher,'session','exec')
assert launcher.index('gate.validate(') < launcher.index('env["ALSA_CONFIG_PATH"]=str(muted)') < launcher.index('["record"](model)') < launcher.index('os.execve(')
assert os.geteuid() == 1000 and root != Path('/')
plan = runpy.run_path(str(base/'audio111/playback-plan.py'))
report = runpy.run_path(str(base/'audio111/report.py'))
for model,(name,compat) in plan['PROFILES'].items():
    with tempfile.TemporaryDirectory() as t:
        fake = Path(t)
        dt = fake/'sys/firmware/devicetree/base'
        sound = fake/'sys/class/sound'
        sound.mkdir(parents=True)
        (dt/'sound').mkdir(parents=True)
        (dt/'model').write_bytes(name)
        (dt/'compatible').write_bytes(compat)
        (dt/'sound/model').write_bytes(plan['MODEL'])
        (dt/'sound/compatible').write_bytes(plan['COMPAT'])
        profile = Path('usr/share/banana/sm7750/shared-profiles')/model/'preload.json'
        (fake/profile).parent.mkdir(parents=True)
        (fake/profile).write_bytes((root/profile).read_bytes())
        data = fake/'data'
        logs = data/'banana/logs'
        logs.mkdir(parents=True)
        target = logs/'sm7750-audio-boot.json'
        def read(stage):
            state = report['classify'](fake,model)
            assert state == dict(schema=1,board=model,stage=stage,gpu_only=True,
                                 playback='muted',jack='not-probed'),state
            report['store'](data,state)
            assert json.loads(target.read_bytes())==state
            assert list(logs.iterdir())==[target]
        read('registration')
        card = sound/'card2'
        (card/'device').mkdir(parents=True)
        (card/'device/of_node').symlink_to(dt/'sound')
        for n,entry in enumerate(('controlC2','pcmC2D0p','pcmC2D1p')):
            (card/entry).mkdir()
            (card/entry/'dev').write_text(f'116:{n+14}\n')
            (sound/entry).symlink_to(card/entry)
        read('visibility')
        (fake/'dev/snd').mkdir(parents=True)
        read('visibility')
        other = fake/'keep'
        other.write_text('preserved')
        target.unlink()
        target.symlink_to(other)
        for case in ('file','directory'):
            if case=='directory':
                logs.rename(logs.with_name('real'))
                logs.symlink_to(fake)
            try:
                report['store'](data,{})
            except (OSError,ValueError):
                pass
            else:
                raise AssertionError(case)
            assert other.read_text()=='preserved'
            assert not (fake/target.name).exists()
        print('PASS',model,'registration, visibility, replacement, symlink refusal')
