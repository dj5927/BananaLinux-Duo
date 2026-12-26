"""Timing includes settings construction and disposable profile generation only."""
from pathlib import Path
import sys,os,runpy,time,subprocess,shutil,json,statistics
root,tmp,new=map(Path,sys.argv[1:4])
old=Path(sys.argv[4]) if len(sys.argv)>4 else root/'usr/libexec/banana/ra-settings.py'
data=tmp/'data/banana'
data.mkdir(parents=True)
original=subprocess.run
probes=[]
def launch(cmd,**kw):
    assert cmd[2]=='probe'
    probes.append(cmd[1])
    return original(["/usr/bin/qemu-aarch64","-L",str(root),str(root/"usr/bin/python3.14"),"-B"]+cmd[1:],**kw)
subprocess.run=launch
modules=[runpy.run_path(str(code)) for code in (old,new)]
cache=data/'cache/ra-options'
native=data.parent/'retroarch/config/FinalBurn Neo'
native.mkdir(parents=True)
(native/'FinalBurn Neo.opt').write_text('fbneo-allow-patched-romsets = "enabled"\n')
(native/'sf2.cfg').write_text('audio_latency = "64"\n')
def run(index,game,expected,command='prepare'):
    mod=modules[index]
    args=mod['parser']().parse_args([command,'--system','fbneo','--core','fbneo','--game',game,'--data',str(data),'--frontend','bananafront'])
    before=len(probes)
    start=time.monotonic()
    s=mod['Settings'](args)
    if command!='prepare':
        assert s.meta['options'] and len(probes)-before==expected
        return s
    s.frontend='bananafront'
    result=s.prepare(tmp/'run','bananafront')
    ms=round((time.monotonic()-start)*1000,1)
    assert len(probes)-before==expected,(command,index,len(probes)-before)
    assert result['active'] and s.name=='FinalBurn Neo'
    base=Path(result['stage'])
    files={}
    for path in base.rglob('*'):
        v=path.read_bytes() if path.is_file() else b''
        files[str(path.relative_to(base))]=v.replace(os.fsencode(base),b'STAGE')
    assert any(b'fbneo-allow-patched-romsets' in v for v in files.values())
    return ms,files,s
times=[[],[]]
for i,stem in enumerate(['sf2','1942','한글 폴더/galaga']):
    game='/data/roms/fbneo/'+stem+'.zip'
    outputs={}
    for index in ([0,1] if i%2==0 else [1,0]):
        if cache.exists():shutil.rmtree(cache)
        ms,outputs[index],s=run(index,game,1-index)
        times[index].append(ms)
        assert run(index,game,0)[1]==outputs[index]
    assert outputs[0]==outputs[1],stem
    print("PASS cold and warm",stem,times[0][-1],times[1][-1],flush=True)
print("median ms",*[statistics.median(x) for x in times],flush=True)
if cache.exists():shutil.rmtree(cache)
s=run(1,game,1,'view')
opt=s.meta['options'][0]
key='core.'+opt['key']
value=opt['values'][0][0]
for path,values in [(s.base_scope,{'ra.video_scale_integer':'true'}),(s.scope,{key:value,'map.input_player1_btn_a':'1'})]:
    path.parent.mkdir(parents=True,exist_ok=True)
    path.write_text(json.dumps(dict(version=1,system='fbneo',core='fbneo',game=game,values=values)))
    shutil.rmtree(cache)
    fixed=run(1,game,1)
    baseline=run(0,game,0)
    assert fixed[1]==baseline[1] and fixed[2].meta==baseline[2].meta
    assert not fixed[2].defer_fbneo
    print("PASS overrides",list(values),flush=True)
s.scope.unlink()
s.base_scope.unlink()
shutil.rmtree(cache)
for cmd in ("view","set","unset","batch","reset"):
    assert not run(1,game,int(cmd=="view"),cmd).defer_fbneo
print("PASS menu and edit metadata")
os.environ.pop('BANANA_BF_PROBE_RECEIPT')
assert not run(1,game,0)[2].defer_fbneo
print('PASS normal probe without owner receipt')
