from pathlib import Path
import hashlib,json,sys
root,engine=map(Path,sys.argv[1:])
base=root/'usr/lib/banana/owner-gpu-test'
arm=base/'armsx2/armsx2-sdl'
manifest=base/'armsx2-owner-manifest.json'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
if sha(arm)!='d6f64cdf73712f7f58f385bfb8c99f7339ef66e2621fbe472fe89ec360b4d69c' or sha(manifest)!='f6d26c1b2324361fa76f58320fb67db498785bf856a7490b8e348f5acea04ace':raise ValueError('wrong base')
data=json.loads(manifest.read_bytes())
item,=[i for i in data['files'] if i['path']=='armsx2/armsx2-sdl']
item.update(bytes=engine.stat().st_size,sha256=sha(engine))
arm.write_bytes(engine.read_bytes())
manifest.write_text(json.dumps(data,sort_keys=True)+'\n')
for p in (arm,manifest):print(sha(p),p.relative_to(root))
