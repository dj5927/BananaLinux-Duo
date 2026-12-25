from pathlib import Path
import sys,shutil
src=Path(sys.argv[1])
s=(src/'handoff.py').read_text()
a=s.index('    game = cmd(')
b=s.index('    with trace(',a)
s=s[:a]+'''    if core: raise ValueError("expected SDL3 fixture only")
    import os
    frames=os.environ['TEST_FRAMES']
    game = cmd(Path("client").resolve(), frames)
    lib=Path("candidate").resolve() if os.getenv("SDL71_CANDIDATE")=="1" else root/"usr/lib/banana/sm7750-ps2-test"
    if not (lib/"libSDL3.so.0").is_file(): raise ValueError("missing test library")
    ld=next(i for i,arg in enumerate(game) if str(arg).startswith("LD_LIBRARY_PATH="))
    game[ld]="LD_LIBRARY_PATH="+str(lib)+":"+game[ld].split("=",1)[1]
'''+s[b:]
a=s.index("            with (t/'retroarch.log')")
b=s.index("            mark('return')",a)
s=s[:a]+'''            sp.run(game,env=dict(client,SDL_AUDIO_DRIVER="alsa"),check=True,timeout=12)
            mark('game exited')
'''+s[b:]
Path('handoff.py').write_text(s.replace('in RetroArch','in SDL3').replace("raise ValueError('incorrect game frame count')","raise ValueError(('game frame count', len(game)))"))
for name in ('phase_trace.py','wavecheck.py'):
    shutil.copyfile(src/name,name)
Path('graph.py').write_text((src/'graph.py').read_text().replace("dir='/tmp'","dir='/dev/shm'"))
