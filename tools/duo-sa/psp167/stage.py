from pathlib import Path
import json,hashlib,subprocess,sys
here=Path(__file__).resolve().parent
dest=Path(sys.argv[1])
cache=Path('/mnt/g/Duo-Front-raw-cache18')
def read(path):
    return subprocess.check_output(['unsquashfs','-cat',cache/'root-Strip166.squashfs',path])
def sha(data):return hashlib.sha256(data).hexdigest()
def change(s,old,new):
    if s.count(old)!=1:raise ValueError(old)
    return s.replace(old,new)
binpath='usr/lib/banana/owner-gpu-test/'
main='usr/libexec/banana/run-owner-ppsspp'
status='usr/libexec/banana/lite_status.py'
psp=binpath+'ppsspp-owner-manifest.json'
ps2=binpath+'armsx2-owner-manifest.json'
engine=binpath+'ppsspp/PPSSPPSDL'
ui='usr/bin/banana-ui'
orig={p:read(p) for p in [main,status,psp,ps2,engine,ui]}
assert sha(orig[engine])=='50fc0d9bcd3039e60104ae268b61c37afa59c9af7daf84ccf940dd0f336a7b10'
assert sha(orig[ui])=='55457fa2e4b40d07f1d4caea5592fc3cf8948633dbe33b01999f846db6ec0ebd'
assert sha(orig[main])=='503e72b9d05ba599c688e24d3717fb6e56cb0914aca6aaaebe0a854e301c43a3'
assert sha(orig[status])=='d51cfde35723b625d25bc81fefcaddca9b681bd51cde8daac4c14a0625693a7c'
s=orig[main].decode()
s=change(s,'def need(ok,msg):',(here/'bridge.inc').read_text()+'\ndef need(ok,msg):')
s=change(s,"playing = state == b'G'","playing,detail = state167(state)")
s=change(s,"report('PPSSPP', 'quit,menu' if playing else 'quit')","report(detail, CAPS167 if playing else 'quit')")
a=s.index('                            elif c.strip()==b"MENU_TOGGLE"')
b=s.index('                log.write(f"Owner PPSSPP supervisor:',a)
s=s[:a]+'''                            elif not stop and c.strip():
                                cmd=translate167(c.strip(),playing)
                                if cmd:
                                    try:control.send(cmd)
                                    except (BlockingIOError, ConnectionRefusedError):
                                        log.write(b"PSP command unavailable\\n")
''' +s[b:]
t=change(orig[status].decode(),"('quit', 'quit,menu')","('quit', 'quit,menu', 'quit,save,load,menu,fast')")
compile(s,main,'exec');compile(t,status,'exec')
payload={main:s.encode(),status:t.encode(),engine:(cache/'psp167/PPSSPPSDL').read_bytes(),ui:(cache/'psp167/banana-ui').read_bytes()}
m=json.loads(orig[psp])
r,=[r for r in m['files'] if r['path']=='ppsspp/PPSSPPSDL']
assert r['sha256']==sha(orig[engine])
r.update(sha256=sha(payload[engine]),bytes=len(payload[engine]))
payload[psp]=(json.dumps(m,sort_keys=True)+'\n').encode()
a=json.loads(orig[ps2])
key='depends_on_ppsspp_overlay_manifest_sha256'
assert a[key]==sha(orig[psp])
a[key]=sha(payload[psp])
payload[ps2]=(json.dumps(a,sort_keys=True)+'\n').encode()
dest.mkdir()
for path,data in payload.items():
    file=dest/path
    file.parent.mkdir(parents=True,exist_ok=True)
    file.write_bytes(data)
    print(sha(data),path)
