#!/usr/bin/env python3
"""No network reads: headless script supplies a documentation IPv4 address."""
from pathlib import Path
from PIL import Image, ImageChops
import os
import subprocess
import sys
import tempfile
ROOT=Path(__file__).resolve().parents[2]
UI=Path(sys.argv[1]).resolve()

def img(base,name,screen='top'):
    return Image.open(base/(name+'-'+screen+'.png')).convert('RGB')
def delta(a,b):
    return ImageChops.difference(a,b).getbbox()

with tempfile.TemporaryDirectory(prefix='wifi-address-headless-') as temp:
    for width in (1280,1707):
        base=Path(temp)/str(width)
        (base/'data').mkdir(parents=True)
        (base/'roms').mkdir()
        (base/'data/settings.conf').write_text('language = en\ntheme = dark\n')
        script=("home 0; wait 2200; wifiaddr none; shot homeoff; "
                "wifiaddr 198.51.100.123; shot homeon; "
                "wifiaddr none; shot homecleared; press start; shot settingsoff; "
                "wifiaddr 198.51.100.123; shot settingson")
        subprocess.run([str(UI),'--assets',str(ROOT/'ui/assets/rnds'),
                        '--banana',str(ROOT/'ui/assets/banana'),'--splash',str(ROOT/'ui/assets/splash'),
                        '--systems',str(ROOT/'system/rootfs/etc/banana/systems.conf'),
                        '--roms',str(base/'roms'),'--data',str(base/'data'),
                        '--brand','Alpha 0.8.0-alpha.6','--headless',str(base)+'/',
                        '--size','1280x960','--top-width',str(width),'--script',script],
                       check=True,env=dict(os.environ,BANANA_FAKE_NOW='1700000000'))
        before=img(base,'homeoff')
        assert before.size==(width,960)
        box=delta(before,img(base,'homeon'))
        if width==1707:
            assert box, 'Duo address not drawn'
        if box:
            assert box[0]>450 and box[2]<width-180 and box[1]>=35 and box[3]<=105,box
        assert delta(before,img(base,'homecleared')) is None,'address remains after disconnect'
        assert delta(img(base,'homeoff','bot'),img(base,'homeon','bot')) is None
        assert delta(img(base,'settingsoff'),img(base,'settingson')) is None,'settings has no status bar; must stay unchanged'
        print('PASS',width,'address delta',box,'disconnect restores frame; Settings unchanged')
