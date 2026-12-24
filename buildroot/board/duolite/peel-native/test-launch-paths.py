#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Test exact transformed run-peel, using a stand-in frontend and dummy path text.
No DRM, emulator, actual ROM, BIOS, audio or real user data are accessed.
"""
import os, subprocess, tempfile, sys
from pathlib import Path
source, config=map(Path,sys.argv[1:])
with tempfile.TemporaryDirectory(prefix='peel-launch-') as t:
    root=Path(t).resolve()
    runtime=root/'runtime';runtime.mkdir();(root/'run').mkdir()
    state=root/'data/peel-duolite';state.mkdir(parents=True)
    (runtime/'duolite').write_text('duolite\n')
    (runtime/'core-options.cfg').write_bytes(config.read_bytes())
    (root/'VERSION').write_text('fixture\n')
    for name in ('azahar_libretro.so','azahar_vulkan_libretro.so'):
        (runtime/name).touch() # not a real ELF; mock never loads it
    for name in ('one.fixture.3dsx','two.fixture.3dsx'):
        (root/name).write_text('dummy test path, not a ROM\n')
    script=source.read_text()
    for absolute in ('/run/','/data/','/sys/'):
        script=script.replace(absolute,t+absolute)
    (root/'run-peel').write_text(script)
    stub=runtime/'peel'
    stub.write_text("""#!/bin/sh
set -eu
test "$PEEL_SAVE" = "$PWD/data/peel-duolite/save"
test "$PEEL_SYSTEM" = "$PWD/data/peel-duolite/system"
grep -Fqx 'citra_use_libretro_save_path = "LibRetro Default"' "$PEEL_OPTS"
grep -Fqx 'citra_use_virtual_sd = "enabled"' "$PEEL_OPTS"
case "${PEEL_VK_DIRECT:-0}" in
 1) backend=vulkan ;;
 *) backend=opengl ;;
esac
test "$MESA_SHADER_CACHE_DIR" = "$PWD/data/peel-duolite/mesa/$backend"
test -z "${VK_ICD_FILENAMES:-}${GBM_BACKENDS_PATH:-}${VK_DRIVER_FILES:-}"
printf '%s %s %s %s\n' "$$" "$backend" "${2##*/}" "$PEEL_SAVE" >> calls
if [ "$backend" = vulkan ] && [ "$simulate" = fail ]; then exit 1; fi
if [ -n "${PEEL_RENDERER_MARK:-}" ]; then rm -f "$PEEL_RENDERER_MARK"; fi
# Synthetic persistence witness, no save format compatibility claim.
mkdir -p "$PEEL_SAVE/Azahar/nand"
printf '%s\n' "${2##*/}" >> "$PEEL_SAVE/Azahar/nand/mock-history"
exit 0
""")
    stub.chmod(0o755)
    # Conflicting local options must not override shared storage.
    override=state/'core-options.cfg'
    override.write_text('citra_use_libretro_save_path = "Citra Default"\ncitra_use_virtual_sd = "disabled"\n')
    env=dict(PATH='/usr/bin:/bin',HOME=t,PEEL_SUPERVISED='1',
             VK_ICD_FILENAMES='invalid',GBM_BACKENDS_PATH='invalid',VK_DRIVER_FILES='invalid')
    cases=[('opengl','ok','one.fixture.3dsx'),('vulkan','ok','two.fixture.3dsx'),
           ('vulkan','fail','one.fixture.3dsx'),('vulkan','ok','two.fixture.3dsx')]
    for backend,simulate,title in cases:
        (state/'settings.conf').write_text('peel_renderer = '+backend+'\n')
        subprocess.run(['sh','./run-peel',str(root/title)],cwd=root,
                       env=dict(env,simulate=simulate),check=True,timeout=25)
    calls=[line.split() for line in (root/'calls').read_text().splitlines()]
    assert [(c[1],c[2]) for c in calls]==[
        ('opengl','one.fixture.3dsx'),('vulkan','two.fixture.3dsx'),
        ('vulkan','one.fixture.3dsx'),('opengl','one.fixture.3dsx'),
        ('opengl','two.fixture.3dsx')],calls
    assert len({c[0] for c in calls})==5 and len({c[3] for c in calls})==1
    assert (state/'save/Azahar/nand/mock-history').read_text().splitlines()==[
        'one.fixture.3dsx','two.fixture.3dsx','one.fixture.3dsx','two.fixture.3dsx']
    assert 'Citra Default' in override.read_text() # don't change user config
print('PASS two-title GLES/Vulkan/failure/relaunch fresh five PIDs, stable save root, separate renderer caches, forced per-launch options; mock only')
