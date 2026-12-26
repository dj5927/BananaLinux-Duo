from pathlib import Path
import hashlib,json,sys
root,engine=map(Path,sys.argv[1:])
base=root/'usr/lib/banana/owner-gpu-test'
arm=base/'armsx2/armsx2-sdl'
manifest=base/'armsx2-owner-manifest.json'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
if sha(arm)!='e8c8175b2006ede7be8ad2889e7ce9aaad413f9dfafa7651a017562e1b08ef21' or sha(manifest)!='335b56a0a7c7220b922b6562f46164dbb3b7d8dd154ed1af8b831398e9f6375a':raise ValueError('wrong base')
data=json.loads(manifest.read_bytes())
item,=[i for i in data['files'] if i['path']=='armsx2/armsx2-sdl']
item.update(bytes=engine.stat().st_size,sha256=sha(engine))
arm.write_bytes(engine.read_bytes())
manifest.write_text(json.dumps(data,sort_keys=True)+'\n')
for p in (arm,manifest):print(sha(p),p.relative_to(root))
