#!/usr/bin/env python3
"""Exercise the actual patched BananaUI with non-destructive input sequences."""
from pathlib import Path
import os
import subprocess
import tempfile

from PIL import Image, ImageChops

HERE = Path(__file__).resolve().parent
SRC = HERE.parents[1]
BINARY = SRC/"ui/banana-ui"


def example(directory, name, board, body):
    base=Path(directory)/name
    base.mkdir()
    for n in ("data","run","roms"):
        (base/n).mkdir()
    config=base/"data/settings.conf"
    value="language = en\nmotion = off\ntheme = dark\n"
    config.write_text(value)
    helper=base/"update-test"
    trace=base/"update-trace"
    helper.write_text('#!/bin/sh\nprintf "%s\\n" "$*" >> "$FIXTURE_UPDATE_TRACE"\n')
    helper.chmod(0o700)
    env={**os.environ,"BANANA_BOARD":board,"BANANA_RUN":str(base/"run"),"BANANA_UPDATE":str(helper),
         "FIXTURE_UPDATE_TRACE":str(trace),"BANANA_VERSION":"0.8.0.41-duo-alpha.6"}
    p=subprocess.run([str(BINARY),"--assets",str(SRC/"ui/assets/rnds"),"--splash",str(SRC/"ui/assets/splash"),
                      "--banana",str(SRC/"ui/assets/banana"),"--systems",str(SRC/"system/rootfs/etc/banana/systems.conf"),
                      "--roms",str(base/"roms"),"--data",str(base/"data"),"--headless",str(base)+"/",
                      "--size","1280x960","--top-width","1707" if board=="duolite" else "1280","--script",body],
                     cwd=SRC,env=env,capture_output=True,text=True)
    (base/"process.log").write_text(p.stderr+chr(10)+p.stdout)
    return base,p,trace


def img(root,name,panel):
    with Image.open(root/(name+"-"+panel+".png")) as png:
        return png.convert("RGB")


def pixels(root,name,other,panel):
    a=img(root,name,panel)
    b=img(root,other,panel)
    return ImageChops.difference(a,b).getbbox()


with tempfile.TemporaryDirectory(prefix="settings-host-renders-") as d:
    pre="press start; settingssection System; settingskey sys_updates; shot before; press a; shot after; "
    lite,p,trace=example(d,"lite-updates","duolite",pre+"settingskey sys_updates;")
    assert p.returncode==0,p.stderr
    assert not trace.exists(),"disabled Updates tried to call the helper"
    assert pixels(lite,"before","after","bot") is None,"disabled Updates navigated"
    lite_hidden,p,trace=example(d,"lite-missing-updates","duolite",pre+"settingssection Updates; settingskey update;")
    assert p.returncode==2 and "Missing setting update" in p.stderr,p.stderr
    assert not trace.exists()
    lite_private,p,trace=example(d,"lite-no-private-profile","duolite","press start; settingssection System; settingskey private_ota_update;")
    assert p.returncode==2 and "Missing setting private_ota_update" in p.stderr,p.stderr
    assert not trace.exists(),"unprofiled root exposed private local action"
    print("PASS Lite Update is informational (A does not navigate or call updater), and no dormant update control can be selected")

    for board in ("rgds","rgds-plus"):
        normal,p,trace=example(d,board+"-updates",board,pre+"settingskey update; shot menu; press a; shot advanced;")
        assert p.returncode==0,p.stderr
        assert pixels(normal,"before","after","bot") is not None,"RG DS Updates page no longer opens"
        assert pixels(normal,"menu","advanced","bot") is not None,"RG DS Update action no longer opens"
        assert trace.read_text()=="list\n",trace.read_text()
        print("PASS "+board+" reaches normal Updates > Update with fake list helper")

    sc="press start; settingssection Other systems; settingskey video_monitor_index; shot before; press a; press right; shot after;"
    lite,p,trace=example(d,"lite-screen","duolite",sc)
    assert p.returncode==0,p.stderr
    assert pixels(lite,"before","after","bot") is None,"Lite Screen unexpectedly changed or navigated"
    # Never submit a value change on RG DS: its real screen preference points
    # to /data/retroarch; only select/render the row on those boards.
    for board in ("rgds","rgds-plus"):
        normal,p,trace=example(d,board+"-screen",board,sc.partition("press a;")[0])
        assert p.returncode==0,p.stderr
        n=img(normal,"before","bot")
        l=img(lite,"after","bot")
        diff=ImageChops.difference(n,l).getbbox()
        assert diff is not None
    print("PASS Lite Screen is read-only; both RG DS boards keep a distinct selector")
