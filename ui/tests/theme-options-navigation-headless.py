#!/usr/bin/env python3
"""Actual Settings touch and key paths; no device/host settings are mutated."""
import os
import subprocess
import sys
import tempfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
UI=Path(sys.argv[1]).resolve()
with tempfile.TemporaryDirectory(prefix='theme-options-navigation-') as t:
    root=Path(t)
    themes=root/'themes'
    themes.mkdir()
    (themes/'fixture.json').write_text('{"name":"Fixture","base":"dark","accent":"blue"}')
    for theme in ('dark','light','carts','user:fixture','user:missing'):
        for x in (100,550):
            base=root/(theme.replace(':','-')+'-'+str(x))
            (base/'data').mkdir(parents=True)
            (base/'roms').mkdir()
            conf=base/'data/settings.conf'
            conf.write_text(f'language = en\ntheme = {theme}\nmotion = on\n')
            # D-pad must reach Theme options, leave, and reopen via an
            # actual selected label/value tap; using the real same page
            # press/return logic. Direct test selection only asserts the
            # current section contains the real options after entry.
            script=("press start; settingssection Display & sound; press down; press a; "
                    "settingskey accent; press b; settingskey theme_options; "
                    "press up; press down; press right; settingskey motion; press b; "
                    "settingssection Display & sound; "
                    f"touch 1 {x} 165; touch 1 {x} 165; settingskey motion; "
                    "press right; shot changed; press b; settingskey theme_options")
            subprocess.run([str(UI),'--assets',str(ROOT/'ui/assets/rnds'),'--splash',str(ROOT/'ui/assets/splash'),
                            '--banana',str(ROOT/'ui/assets/banana'),'--systems',str(ROOT/'system/rootfs/etc/banana/systems.conf'),
                            '--roms',str(base/'roms'),'--data',str(base/'data'),'--headless',str(base)+'/',
                            '--size','1280x960','--top-width','1707','--script',script],
                           env=dict(os.environ,BANANA_THEMES=str(themes)),check=True,capture_output=True,text=True)
            assert 'motion = off' in conf.read_text(), f'real setting not written: {theme}/{x}'
        print("PASS",theme,"D-pad/A/right, touch label/value, submenu option persisted, back returns")
