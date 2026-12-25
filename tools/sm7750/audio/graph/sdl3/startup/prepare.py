"""Apply to a fresh test directory previously prepared by sdl3/prepare.py."""
from pathlib import Path
p=Path('handoff.py')
s=p.read_text()
anchor='    frames=os.environ'
if s.count(anchor)!=1 or s.count('SDL_AUDIO_DRIVER="alsa"')!=1:raise ValueError("unexpected handoff")
s=s.replace(anchor,'''    plugin=Path(os.environ['PLUGIN']).resolve(strict=True)
    if not (plugin/'libasound_module_pcm_pipewire.so').is_file():
        raise ValueError("missing ALSA plugin")
    client["ALSA_PLUGIN_DIR"]=str(plugin)
'''+anchor)
p.write_text(s)
