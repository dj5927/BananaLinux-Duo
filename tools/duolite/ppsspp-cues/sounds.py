"""Restore the seven PPSSPP menu cues on a disposable private Lite overlay."""
from pathlib import Path
import hashlib,json,re,sys,wave
def need(ok,detail):
    if not ok:raise ValueError(detail)
def sha(data):return hashlib.sha256(data).hexdigest()
def verify(root,source,stage):
    need(root.resolve()!=Path('/'),'use a private build root')
    base=root/'usr/lib/banana/owner-gpu-test'
    psp=base/'ppsspp-owner-manifest.json'
    ps2=base/'armsx2-owner-manifest.json'
    p=json.loads(psp.read_bytes())
    a=json.loads(ps2.read_bytes())
    need(p['scope']=='duolite-owner-ppsspp-gles-test-v1' and p['ppsspp_source']=='facf1f401c5fe1cf56c66463352c80ec1f2f7419','wrong PSP build')
    key='depends_on_ppsspp_overlay_manifest_sha256'
    need(a[key]==sha(psp.read_bytes()),'PS2 dependency')
    hashes={name:digest for digest,name in (row.split() for row in Path(__file__).with_name('sounds.sha256').read_text().splitlines())}
    cpp=(source/'UI/BackgroundAudio.cpp').read_text()
    names=re.findall(r'filename = "(sfx_[a-z_]+\.wav)";',cpp)
    need(len(names)==len(hashes)==7 and set(names)==set(hashes),'sound list changed')
    payload={}
    for name in names:
        src=source/'assets'/name
        data=src.read_bytes()
        need(sha(data)==hashes[name],name)
        with wave.open(str(src),'rb') as f:
            need(f.getnchannels()==2 and f.getsampwidth()==2 and f.getframerate() in (44100,48000),name)
            n=f.getnframes()
            samples=f.readframes(n)
            need(n>0 and len(samples)==4*n and any(samples),name)
        rel='ppsspp/assets/'+name
        dest=base/rel
        rows=[item for item in p['files'] if item['path']==rel]
        row=dict(path=rel,bytes=len(data),sha256=hashes[name])
        if stage:
            need(not rows and not dest.exists() and not dest.is_symlink(),rel)
            payload[dest]=data
            p['files'].append(row)
        else:
            need(rows==[row] and dest.read_bytes()==data,rel)
    if stage:
        p['assets']='private Lite test with source-matched PPSSPP UI cues; not for redistribution'
        payload[psp]=(json.dumps(p,sort_keys=True)+'\n').encode()
        a[key]=sha(payload[psp])
        payload[ps2]=(json.dumps(a,sort_keys=True)+'\n').encode()
        for path,data in payload.items():
            temp=path.with_name(path.name+'.new85')
            with temp.open('xb') as f:f.write(data)
            temp.chmod(0o644)
            temp.replace(path)
        return verify(root,source,False)
    print('PASS 7 PPSSPP source WAV samples, manifest and PS2 dependency')
if __name__=='__main__':
    need(len(sys.argv)==4 and sys.argv[1] in ('stage','check'),'stage|check ROOT SOURCE')
    verify(Path(sys.argv[2]),Path(sys.argv[3]),sys.argv[1]=='stage')
