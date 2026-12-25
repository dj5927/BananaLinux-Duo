"""Stage on a disposable Linux overlay over Cpu63, never on a live system."""
import hashlib,json,sys
from pathlib import Path
root,sdl,pcm=map(Path,sys.argv[1:])
base=root/'usr/lib/banana/owner-gpu-test'
def digest(data):return hashlib.sha256(data).hexdigest()
def replace(path,data):
    if not path.is_file() or path.is_symlink():raise ValueError(path)
    temp=path.with_name(path.name+'.new79')
    with temp.open('xb') as f:f.write(data)
    temp.chmod(path.stat().st_mode&0o777)
    temp.replace(path)
def check(ok):
    if not ok:raise ValueError('not a matching Cpu63 staging root')
check(root.resolve()!=Path('/'))
etc=root/'etc/banana'
identity=etc/'private-ota-identity.json'
info=json.loads(identity.read_bytes())
old='0.8.0.63-beta7'
new='0.8.0.80-beta7'
check(info['board']=='duolite' and info['mode']=='private-owner-only-test' and info['release']==old)
lib=base/'libSDL3.so.0'
plugin=root/'usr/lib/alsa-lib/libasound_module_pcm_pipewire.so'
before=digest(lib.read_bytes())
check(before=='64b3bd232854c0d14c4452fb6addc091171171e5f23b7cff0920a5745a3c6ee8')
check(digest(plugin.read_bytes())=='d0dda14ecb7d7b7f9ce4171595c40da1db61a224b1d99748341ef95b311fb40c')
data=sdl.read_bytes()
updates={}
for name in ('ppsspp','armsx2'):
    path=base/(name+'-owner-manifest.json')
    obj=json.loads(path.read_bytes())
    item,=[i for i in obj['files'] if i['path']==lib.name]
    check(item['sha256']==before and item['bytes']==lib.stat().st_size)
    item.update(bytes=len(data),sha256=digest(data))
    if name=='ppsspp':previous=digest(path.read_bytes())
    else:
        dep='depends_on_ppsspp_overlay_manifest_sha256'
        check(obj[dep]==previous)
        obj[dep]=digest(updates[base/'ppsspp-owner-manifest.json'])
    updates[path]=(json.dumps(obj,sort_keys=True)+'\n').encode()
for name in ('version','release'):
    path=etc/name
    check(path.read_text().strip()==old)
    updates[path]=(new+'\n').encode()
info['release']=new
updates[identity]=(json.dumps(info,sort_keys=True)+'\n').encode()
updates[lib]=data
updates[plugin]=pcm.read_bytes()
check(digest(data)=="3785d61d1f17add8cda33563e008088aab378f6cfd8e46698709a872ee5cb355")
check(digest(updates[plugin])=="8ce3915e1e7c0b3800fe4010db74f5ea59c68038463f9d62df5e11828a6dd4f1")
config=root/"usr/share/pipewire/front.conf"
check(digest(config.read_bytes())=="b108a42cc7920813e3f0e27992bddaed71463de42a8579353864780fa156f37a")
updates[config]=config.read_bytes().replace(b"period-size = 1024",b"period-size = 960").replace(b"headroom = 512",b"headroom = 960")
check(digest(updates[config])=="1306965d53a233a4bfb9c1021e13eada7295c0c24fbc7a5bc708fc46a2cb7cab")
ui=root/"usr/bin/banana-ui"
check(digest(ui.read_bytes())=="45c8633b42522254c3f32caf6c88db3e956d6889bc5fe75671fdb7f30c1271a6")
updates[ui]=Path("banana-ui").read_bytes()
check(digest(updates[ui])=="e4a754ca68f5c68e9e266a1d35983d1f772b9ba6a8aa918a0f947d10cbbd6160")
for path,body in updates.items():replace(path,body)
