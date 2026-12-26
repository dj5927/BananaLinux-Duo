"""Limit synchronous config reads before the BananaFront guest audio handoff."""
from pathlib import Path
import sys

def split(s):
    start=s.index('            const auto driver=getConfValue("/data/retroarch/retroarch.cfg","audio_driver"')
    end=s.index('            logf("menu-audio guest route=',start)
    return s[:start],s[start:end],s[end:]

def change(old):
    if old != """            const auto driver=getConfValue("/data/retroarch/retroarch.cfg","audio_driver","alsa");
            const auto device=getConfValue("/data/retroarch/retroarch.cfg","audio_device","default");
            const auto psChoice=gameCore.empty()?getConfValue(o.data+"/settings.conf","core.psx",
                getConfValue("/etc/banana/settings.conf","core.psx","")):gameCore;
            const bool nativePs=sd.id=="psx" && (psChoice=="duckstation_sa" || psChoice=="duckstation_test");
            const bool allowShared=!pspTool && !nativePs && !nativeKyuhachi && !nativeGbads && !nativeNds && !liteOwnerGpu &&
                (driver.empty()||driver=="alsa") && (device.empty()||device=="default") &&
                (exactCoreRunner("/usr/libexec/banana/run-retroarch ") ||
                 exactCoreRunner("/usr/libexec/banana/run-bananafront ") ||
                 run=="/usr/libexec/banana/run-ps1 %ROM%");
""":
        raise ValueError("unexpected guest route")
    return """            const bool allowShared=[&]() {
                const bool eligible=!pspTool && !nativeKyuhachi && !nativeGbads && !nativeNds && !liteOwnerGpu &&
                (exactCoreRunner("/usr/libexec/banana/run-retroarch ") ||
                 exactCoreRunner("/usr/libexec/banana/run-bananafront ") ||
                 run=="/usr/libexec/banana/run-ps1 %ROM%");
                if(!eligible)return false;
                if(sd.id=="psx") {
                    const auto psChoice=gameCore.empty()?getConfValue(o.data+"/settings.conf","core.psx",
                        getConfValue("/etc/banana/settings.conf","core.psx","")):gameCore;
                    const bool nativePs=(psChoice=="duckstation_sa" || psChoice=="duckstation_test");
                    if(nativePs)return false;
                }
                const auto driver=getConfValue("/data/retroarch/retroarch.cfg","audio_driver","alsa");
                if(!driver.empty() && driver!="alsa")return false;
                const auto device=getConfValue("/data/retroarch/retroarch.cfg","audio_device","default");
                return device.empty() || device=="default";
            }();
"""

if __name__=='__main__':
    p=Path(sys.argv[1])/'main.cpp'
    prefix,old,suffix=split(p.read_text())
    p.write_text(prefix+change(old)+suffix)
