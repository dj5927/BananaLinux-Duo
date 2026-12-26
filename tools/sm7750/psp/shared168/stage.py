from pathlib import Path
import json,hashlib,subprocess,sys
here=Path(__file__).resolve().parents[3]/'duo-sa/psp167'
dest=Path(sys.argv[1])
cache=Path('/mnt/g/Duo-Front-raw-cache18')
def read(path):
    return subprocess.check_output(['unsquashfs','-cat','sm155/A.sqfs',path])
def sha(data):return hashlib.sha256(data).hexdigest()
def change(s,old,new):
    if s.count(old)!=1:raise ValueError(old)
    return s.replace(old,new)
binpath='usr/lib/banana/sm7750-psp-test/'
main='usr/libexec/banana/sm7750/psp/supervisor.py'
status='usr/libexec/banana/sm7750/psp/lite_status.py'
psp=binpath+'ppsspp-owner-manifest.json'
engine=binpath+'ppsspp/PPSSPPSDL'
ui='usr/bin/banana-ui'
orig={p:read(p) for p in [main,status,psp,engine,ui]}
assert sha(orig[engine])=='2ba1eb5c8dcc3024355891e1c8c58112e9bc85ef80d67a0838949360a7d18a4a'
assert sha(orig[ui])=='d4fbfd37f631903e41e64a3bc1b5544566ecc118b986b4c8794efaa4c4791e18'
assert sha(orig[main])=='07e64ca4bbc6bfbeee4bd7429ea6e55fc6e8efd28e231f9c53bdcb15ad0b8089'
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
payload={main:s.encode(),status:t.encode(),engine:(cache/'psp168/PPSSPPSDL').read_bytes(),ui:(cache/'psp168/banana-ui').read_bytes()}
assert sha(payload[ui])=='a0b290e70be8302fc330f83e41069913d90a7a01079e1b3ae440b35030e62613'
assert sha(payload[engine])=='70dcb50099bb7d2ae6f314093509d2e99ebd26c16c800e60d5fb314c61eb132b'
m=json.loads(orig[psp])
r,=[r for r in m['files'] if r['path']=='ppsspp/PPSSPPSDL']
assert r['sha256']==sha(orig[engine])
r.update(sha256=sha(payload[engine]),bytes=len(payload[engine]))
payload[psp]=(json.dumps(m,sort_keys=True)+'\n').encode()
dest.mkdir()
for path,data in payload.items():
    file=dest/path
    file.parent.mkdir(parents=True,exist_ok=True)
    file.write_bytes(data)
    print(sha(data),path)
