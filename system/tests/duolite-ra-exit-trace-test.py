#!/usr/bin/env python3
"""Compile exact exit trace and check save/teardown sequence remains stock."""
import argparse,subprocess,tempfile
from pathlib import Path
p=argparse.ArgumentParser();p.add_argument("source",type=Path);a=p.parse_args()
s=a.source.read_text()
def ordered(section,start,body,finish):
    assert section.index(start)<section.index(body)<section.index(finish)
quit=s[s.index("bool retroarch_main_quit(void)"):s.index("enum retro_language retroarch_get_language_from_iso")]
ordered(quit,'state-flush.begin','content_wait_for_save_state_task();','state-flush.done')
assert quit.index('command_event_save_auto_state();')<quit.index('content_wait_for_save_state_task();')
deinit=s[s.index("case RARCH_CTL_MAIN_DEINIT:"):s.index("case RARCH_CTL_SET_BLOCK_CONFIG_READ:")]
ordered(deinit,'raw-save.begin','command_event(CMD_EVENT_SAVE_FILES, NULL);','raw-save.done')
ordered(deinit,'libretro-core.begin','command_event(CMD_EVENT_CORE_DEINIT, NULL);','libretro-core.done')
assert deinit.index('command_event(CMD_EVENT_SAVE_FILES, NULL);')<deinit.index('command_event(CMD_EVENT_CORE_DEINIT, NULL);')
driver=s[s.index("void driver_uninit(int flags"):s.index("static void retroarch_deinit_drivers")]
ordered(driver,'drivers.video-input.begin','video_driver_free_internal();','drivers.video-input.done')
ordered(driver,'drivers.audio.begin','audio_driver_deinit();','drivers.audio.done')
ordered(driver,'drivers.midi.begin','midi_driver_free();','drivers.midi.done')
i=s.index("static void banana_duo_exit_phase(");j=s.index("\n}",i)+2
with tempfile.TemporaryDirectory(prefix="ra-exit-phase-") as td:
    d=Path(td);c=d/"t.c";exe=d/"t"
    c.write_text('#include <stdio.h>\n#include <stdlib.h>\n#include <string.h>\nstatic long long cpu_features_get_time_usec(void){return 1234000;}\n'+s[i:j]+
                 '\nint main(void){banana_duo_exit_phase("fixture");}\n')
    subprocess.run(["cc","-std=c11","-O2",str(c),"-o",str(exe)],check=True)
    for val in ("","0","unexpected","1"):
        r=subprocess.run([exe],env={"BANANA_DUO_OSD_PORTRAIT":val},capture_output=True,text=True,check=True)
        assert r.stderr==("RA-DUO-EXIT phase=fixture mono_ms=1234\n" if val=="1" else "")
print("PASS exact scoped exit tracing, state/raw save flush before core teardown")
