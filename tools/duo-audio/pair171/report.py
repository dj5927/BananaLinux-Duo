"""Summarize all planned runs, keeping failures and distinguishing missing formats."""
from pathlib import Path
import csv,json,re,runpy,sys
root=Path(sys.argv[1])
check=runpy.run_path(str(Path(__file__).resolve().parents[2]/'sm7750/audio/graph/sdl3/startup/check.py'))['check']
out=csv.writer(sys.stdout,lineterminator='\n')
out.writerow(['round','worker','both_formats_ok','format','menu_first_ms','return_ms','game_init_ms','game_close_ms','graph_xruns','target_xruns','xrun_phase','active_frames','fault'])
for i in range(1,7):
    for n in ([169,170] if i%2 else [170,169]):
        text=(root/f'{i}-{n}.log').read_text()
        ok=check(text)
        blocks=re.split(r'^/dev/shm/sm-pcm-.*$',text,flags=re.M)[1:]
        if not 1<=len(blocks)<=2:raise ValueError((i,n))
        for j in range(2):
            block=blocks[j] if j<len(blocks) else ''
            def get(p):
                m=re.search(p,block)
                return m[1] if m else ''
            events=json.loads(get(r'Observed phases \(us\) (\[.*\])') or '[]')
            t={k:v for v,k in events if k!='cue accepted'}
            cues=[v for v,k in events if k=='cue accepted']
            first=next((v/1000 for v in cues if v<t.get('launch',0)),None)
            ret=next(((v-t['return'])/1000 for v in cues if 'return' in t and v>=t['return']),None)
            phases=[]
            for when,kind in events:
                if not kind.endswith('xrun'):continue
                phase='home'
                for marker in ('launch','game exited','return'):
                    if marker in t and when>=t[marker]:phase=marker
                phases.append(kind+' after '+phase)
            fault=get(r'((?:ValueError|RuntimeError|TimeoutExpired): .*)')
            if not block:fault='not run after failure'
            out.writerow([i,n,int(ok),16*(j+1),first,ret,get(r'init=(\d+)'),get(r'close=(\d+)'),
                get(r'graph xrun messages: (\d+)'),get(r'target xrun messages: (\d+)'),
                ' / '.join(phases),get(r'menu active frames (\[.*?\])'),fault])
