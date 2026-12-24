#!/usr/bin/env python3
"""Render Settings on unequal canvases without DRM or input; pass make host's banana-ui."""
from pathlib import Path
from PIL import Image, ImageChops
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[2]
UI = Path(sys.argv[1]).resolve()
FRAMES = ("groups", "display", "network", "system", "pad")
SCRIPT = (
    "press start; shot groups; settingssection Display & sound; shot display;"
    "settingssection Network; shot network; settingssection System; shot system;"
    "settingskey gamepad_test; press a; shot pad; press b;"
    "settingssection System; shot osd_base; level Volume 55; shot volume;"
    "level Brightness 55; shot brightness"
)


def render(base, top):
    base.mkdir()
    for p in ("roms","data"):
        (base/p).mkdir()
    (base/"data/settings.conf").write_text("language = en\ntheme = dark\n")
    subprocess.run([str(UI), "--assets", str(ROOT/"ui/assets/rnds"),
                    "--splash", str(ROOT/"ui/assets/splash"),
                    "--banana", str(ROOT/"ui/assets/banana"),
                    "--systems", str(ROOT/"system/rootfs/etc/banana/systems.conf"),
                    "--roms", str(base/"roms"), "--data", str(base/"data"),
                    "--headless", str(base)+"/", "--size", "1280x960",
                    "--top-width", str(top), "--script", SCRIPT], check=True)


def shot(base, opname, side="top"):
    return Image.open(base/(opname+"-"+side+".png")).convert("RGB")


def delta(a, b):
    return ImageChops.difference(a, b).getbbox()


with tempfile.TemporaryDirectory(prefix="duo-settings-headless-") as directory:
    t = Path(directory)
    equal, wide = t/"equal", t/"wide"
    render(equal,1280)
    render(wide,1707)
    shift = (1707 - 1280)//2
    seen=set()
    for name in FRAMES:
        lhs, rhs = shot(equal,name), shot(wide,name)
        assert lhs.size==(1280,960) and rhs.size==(1707,960)
        # The gamepad page samples two opaque analog graphs. Bare screen
        # backgrounds use native-coordinate dithering and deliberately do
        # not shift. Other pages have an opaque common foreground.
        areas = ((170, 370, 440, 640), (770, 370, 1070, 640)) if name == "pad" else ((72, 74, 1208, 880),)
        panels = []
        for area in areas:
            a = lhs.crop(area)
            b = rhs.crop((area[0]+shift, area[1], area[2]+shift, area[3]))
            assert delta(a, b) is None, f"top Settings foreground not centered: {name}"
            assert delta(a, rhs.crop(area)) is not None, f"fixture cannot detect left alignment: {name}"
            panels.append(a.tobytes())
        assert delta(shot(equal,name,"bot"),shot(wide,name,"bot")) is None, f"bottom changed: {name}"
        seen.add(tuple(panels))
    assert len(seen)==len(FRAMES), "fixtures did not exercise five distinct Settings screens"
    for name in ("volume","brightness"):
        a=delta(shot(equal,"osd_base"),shot(equal,name))
        b=delta(shot(wide,"osd_base"),shot(wide,name))
        assert a and b and (a[0]+a[2])/2==640, f"equal-panel {name} OSD changed"
        assert abs((b[0]+b[2])/2-853.5)<=.5, f"Duo Lite {name} OSD off-center: {b}"
        assert (a[2]-a[0],a[3]-a[1])==(b[2]-b[0],b[3]-b[1]), f"resized {name} OSD"
        assert delta(shot(wide,"osd_base","bot"),shot(wide,name,"bot")) is None, f"OSD drew on bottom: {name}"
print("PASS five centered top Settings frames, unchanged lower frames, centered unscaled volume/brightness")
