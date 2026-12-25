"""Rebuild one SM SDL3 object and relink separately from the original build."""
from pathlib import Path
import subprocess as sp,sys,hashlib,shlex
src=Path(sys.argv[1]).resolve()
build=src/'buildroot-build'
cm=build/'CMakeFiles/SDL3-shared.dir'
unit=src/'src/audio/alsa/SDL_alsa_audio.c'
if hashlib.sha256(unit.read_bytes()).hexdigest()!='34d0c891b8ac4f7829daba3acd4fee24cb5f1f3d7d3157b79681207d778fdd6c':
    raise ValueError("unknown SDL3 source")
s=unit.read_text()
key='    ALSA_snd_pcm_start(device->hidden->pcm);'
if s.count(key)!=1 or 'ctx->swparams, 1);' not in s:raise ValueError('unexpected playback initialization')
s=s.replace(key,'    if (device->recording) ALSA_snd_pcm_start(device->hidden->pcm);')
dest=Path('candidate').resolve()
dest.mkdir()
local=dest/unit.name
local.write_text(s)
link=shlex.split((cm/'link.txt').read_text())
flags=[arg for row in (cm/'flags.make').read_text().splitlines() if row.startswith(('C_FLAGS =','C_DEFINES =','C_INCLUDES =')) for arg in shlex.split(row.split(' = ',1)[1])]
obj=dest/'alsa.o'
sp.run([*link[:2],*flags,'-I'+str(unit.parent),'-c',local,'-o',obj],cwd=build,check=True)
idx,=[i for i,arg in enumerate(link) if arg.endswith('/SDL_alsa_audio.c.o')]
link[idx]=str(obj)
link[link.index('-o')+1]=str(dest/'libSDL3.so.0')
sp.run(link,cwd=build,check=True)
