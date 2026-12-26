from pathlib import Path
import hashlib,json,sys
root,engine=map(Path,sys.argv[1:])
base=root/'usr/lib/banana/sm7750-ps2-test'
arm=base/'armsx2/armsx2-sdl'
manifest=base/'armsx2-owner-manifest.json'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
if sha(arm)!='16c97a0e1e64d1aaa76fbde9a9b7e981b21456acd5a90dc157b7a240ef209043' or sha(manifest)!='d123a7f84354565b275cbf87a844e74c36c9214e7a80675f8c749fc26677024b':raise ValueError('wrong base')
data=json.loads(manifest.read_bytes())
item,=[i for i in data['files'] if i['path']=='armsx2/armsx2-sdl']
item.update(bytes=engine.stat().st_size,sha256=sha(engine))
arm.write_bytes(engine.read_bytes())
manifest.write_text(json.dumps(data,sort_keys=True)+'\n')
for p in (arm,manifest):print(sha(p),p.relative_to(root))
