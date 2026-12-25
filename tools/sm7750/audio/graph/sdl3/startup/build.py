from pathlib import Path
import hashlib,json,shlex,subprocess as sp,sys
if sys.argv[3:] not in ([],["defer"]):raise ValueError("expected no option or defer")
build=Path(sys.argv[1]).resolve()
out=Path(sys.argv[2]).resolve()
unit,=[row for row in json.loads((build/'compile_commands.json').read_text()) if row['file'].endswith('/pcm_pipewire.c')]
src=build/unit['file']
if hashlib.sha256(src.read_bytes()).hexdigest()!='2b169a3b2f087556dce091f7127a5e1899e019070baf813fa1efa82f1102c328':raise ValueError(src)
target='pipewire-alsa/alsa-plugins/libasound_module_pcm_pipewire.so'
link=shlex.split(sp.check_output(['ninja','-t','commands',target],cwd=build,text=True).splitlines()[-1])
flags=shlex.split(unit['command'])
obj=flags[flags.index('-o')+1]
if link.count(obj)!=1 or link[2]!=target or link[1]!='-o':raise ValueError('unexpected link')
out.mkdir()
text=src.read_text()
key='PW_STREAM_FLAG_AUTOCONNECT |'
if text.count(key)!=1:raise ValueError('unexpected connect flags')
if len(sys.argv)>3:text=text.replace(key,key+'\n                (io->stream == SND_PCM_STREAM_PLAYBACK ? PW_STREAM_FLAG_INACTIVE : 0) |')
if sys.argv[3:]==['defer']:
    wait='while (!pw->negotiated && pw->error >= 0)'
    if text.count(wait)!=1:raise ValueError(wait)
    text=text.replace(wait,'while (io->stream != SND_PCM_STREAM_PLAYBACK && !pw->negotiated && pw->error >= 0)')
    text=text.replace('pw_stream_update_params(pw->stream, params, 1);\n\t\tpw_stream_set_active(pw->stream, true);',
        'pw_stream_update_params(pw->stream, params, 1);\n\t\tif (io->stream != SND_PCM_STREAM_PLAYBACK || pw->activated) pw_stream_set_active(pw->stream, true);')
local=out/src.name
local.write_text(text)
sp.run(flags[:flags.index('-MD')]+[f'-ffile-prefix-map={out}=.', '-o',out/'pcm.o','-c',local],cwd=build,check=True)
link[link.index(obj)]=str(out/'pcm.o')
link[2]=str(out/Path(target).name)
sp.run(link,cwd=build,check=True)
