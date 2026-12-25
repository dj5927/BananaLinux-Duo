from pathlib import Path
import sys
src=Path(sys.argv[1])
s=(src/'graph.py').read_text()
a=s.index("        start('pipewire'")
b=s.index('        if args.gain:',a)
start=s[a:b]
s=s[:a]+'        def restart():\n'+''.join('    '+l for l in start.splitlines(True))+'        restart()\n'+s[b:]
s=s.replace('handoff.run(cmd,env,root,t,args.nes,args.phase_trace)','handoff.run(cmd,env,root,t,args.nes,args.phase_trace,pcm,bits,processes,restart)')
s=s.replace('blocks=handoff.verify(buf,blocks)','if len(blocks)!=2:raise ValueError("expected two recovered menu cues")').replace('(4 if args.handoff else 2)','2')
Path('graph.py').write_text(s)
s=(src/'handoff.py').read_text()
s=s.replace('core=None, phases=False','core, phases, pcm, bits, processes, restart')
old='sp.run(game,env=dict(client,SDL_AUDIO_DRIVER="alsa"),check=True,timeout=12)'
if s.count(old)!=1:raise ValueError('unexpected SDL3 test')
s=s.replace(old,'from fault import interrupt\n            interrupt(game,dict(client,SDL_AUDIO_DRIVER="alsa"),t,pcm,bits,processes,restart)')
Path('handoff.py').write_text(s)
client=(Path(__file__).resolve().parents[2]/'client.c').read_text()
if client.count('pos>=9600')!=2 or client.count('ready<2000)SDL_Delay(2);')!=1:
    raise ValueError('unexpected callback fixture')
Path('pump.c').write_text(client.replace('pos>=9600','pos>=96000').replace(
    'ready<2000)SDL_Delay(2);','ready<4000){SDL_PumpEvents();SDL_Delay(2);}'))
