#!/usr/bin/env python3
"""Safe path and custom audio fallback fixtures for exact private RA route."""
import importlib.util, os, tempfile, threading, time
from pathlib import Path
src=Path(__file__).resolve().parents[1]/"rootfs/usr/libexec/banana/duolite-shared-ra-audio.py"
spec=importlib.util.spec_from_file_location("audio",src);a=importlib.util.module_from_spec(spec);spec.loader.exec_module(a)
with tempfile.TemporaryDirectory(prefix="duolite-ra-shared-") as td:
    r=Path(td);uid=os.getuid()
    def file(name,s):
        p=a.at(r,name);p.parent.mkdir(parents=True,exist_ok=True);p.write_text(s);p.chmod(0o644);return p
    file("/etc/banana/board","duolite\n")
    file("/etc/banana/owner-local-test-only","duolite-owner-local-sd-test-not-ota-v1.0\n")
    file("/etc/banana/duolite-owner-shared-audio-test","duolite-shared-audio-owner-test-v1\n")
    assert not a.eligible(r,uid,readonly=False) # production transport policy remains retired
    assert a.eligible(r,uid,readonly=False,transport=True)
    assert not a.eligible(r,uid,readonly=True,transport=True)
    marker=file("/etc/banana/update-enabled","");assert not a.eligible(r,uid,readonly=False,transport=True);marker.unlink()
    path="/data/retroarch/retroarch.cfg"
    core="pcsx_rearmed";rom="/data/roms/psx/game.cue"
    cfg=file(path,'audio_device = "default"\naudio_driver = "alsa"\nrgui_config_directory = "~/config"\n')
    override=file("/data/retroarch/config/PCSX-ReARMed/game.cfg",'video_smooth = "false"\n')
    original=cfg.read_bytes();assert not a.custom(r,[path],core,rom)
    unrelated=file("/data/retroarch/config/Snes9x/other.cfg",'audio_device = "hw:0,0"\n')
    unknown=file("/data/retroarch/config/PCSX-ReARMed/other.cfg",'audio_driver = "alsathread"\n')
    assert not a.custom(r,[path],core,rom) # no unrelated scan
    assert a.custom(r,[path],"unknown",rom) and a.custom(r,[path],core,"/data/roms/psx/game.m3u")
    # A selected FIFO is rejected without opening/blocking.
    override.unlink();os.mkfifo(override);t0=time.monotonic();assert a.custom(r,[path],core,rom)
    assert time.monotonic()-t0<.25;override.unlink()
    file("/data/retroarch/config/PCSX-ReARMed/game.cfg",'video_smooth = "false"\n')
    # Directory-level override is a real third RA candidate.
    folder=file("/data/retroarch/config/PCSX-ReARMed/psx.cfg",'audio_device = "hw:1,0"\n')
    assert a.custom(r,[path],core,rom);folder.unlink()
    file("/data/retroarch/config/PCSX-ReARMed/game.cfg",'audio_device = "hw:0,0"\n');assert a.custom(r,[path],core,rom)
    file("/data/retroarch/config/PCSX-ReARMed/game.cfg",'audio_driver = "alsathread"\n');assert a.custom(r,[path],core,rom)
    file("/data/retroarch/config/PCSX-ReARMed/game.cfg",'#include "/tmp/unreviewed"\n');assert a.custom(r,[path],core,rom)
    override.unlink();override.symlink_to(cfg);assert a.custom(r,[path],core,rom);override.unlink()
    file("/data/retroarch/config/PCSX-ReARMed/game.cfg",'video_smooth = "false"\n')
    append=file("/run/banana/ra-profile-abc/profile.cfg",'audio_device = "hw:1,0"\n');assert a.custom(r,[path,"/run/banana/ra-profile-abc/profile.cfg"],core,rom)
    append.unlink()
    shared=(a.TAG.decode()+f'pcm.banana_lite_shared {{ type dmix ipc_key {0x42410000+6} ipc_key_add_uid true ipc_perm 0600 slave {{ pcm "hw:3,0" format S16_LE channels 2 rate 48000 period_size 960 buffer_size 2880 }} }}\n'
            'pcm.!default { type asym playback.pcm { type plug slave { pcm "banana_lite_shared" format S16_LE channels 2 rate 48000 } } capture.pcm { type plug route_policy copy slave { pcm "hw:3,2" format S16_LE channels 1 rate 48000 } } }\nctl.!default { type hw card 3 }\n')
    route=file(a.ROUTE,shared)
    status=file("/proc/asound/card3/pcm0p/sub0/status","state: RUNNING\n")
    file("/proc/asound/card3/pcm0p/sub0/hw_params","access: MMAP_INTERLEAVED\nformat: S16_LE\nchannels: 2\nrate: 48000 (48000/1)\nperiod_size: 960\nbuffer_size: 2880\n")
    assert a.hardware_live(r);status.write_text("state: PREPARED\n");assert not a.hardware_live(r);status.write_text("state: RUNNING\n")
    reservation=file(a.OWNER,"123 456\n")
    file("/proc/123/stat","123 (banana-ui) "+" ".join(["S"]+["0"]*18+["456"]+["0"]*5))
    assert a.retained(r,uid) and a.route(r)=="shared" and a.preflight(r,[path],uid,core,rom)=="shared"
    file("/data/retroarch/config/PCSX-ReARMed/game.cfg",'audio_device = "hw:0,0"\n')
    def republish():
        until=time.monotonic()+1
        while not a.exists(r,a.EXCLUSIVE) and time.monotonic()<until:time.sleep(.005)
        assert a.exists(r,a.EXCLUSIVE)
        reservation.unlink()
        route.write_text('pcm.!default { type plug slave.pcm "hw:3,0" }\n')
    t=threading.Thread(target=republish);t.start()
    assert a.preflight(r,[path],uid,core,rom)=="direct";t.join()
    assert cfg.read_bytes()==original and override.read_text()=='audio_device = "hw:0,0"\n'
    route.write_text(a.TAG.decode()+'pcm.banana_lite_shared { type dmix }\npcm.!default { type plug slave.pcm "banana_lite_shared" }\n')
    file(a.OWNER,"123 456\n")
    assert not a.direct(r,uid,timeout=.08)
    print("PASS private marker, effective default, custom per-game/include/symlink, exact direct ACK, preserved saved configs and timeout refusal")
