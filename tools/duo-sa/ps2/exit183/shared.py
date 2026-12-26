from pathlib import Path
import hashlib,json,sys
root,engine=map(Path,sys.argv[1:])
base=root/'usr/lib/banana/sm7750-ps2-test'
arm=base/'armsx2/armsx2-sdl'
manifest=base/'armsx2-owner-manifest.json'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
if sha(arm)!='0f3ba4e3cb525e471b1fa8f3e3b0e7aecdc35b1ca3b00aae6ad403b25126babd' or sha(manifest)!='4689a810aa642a2f75e60a9f501f2c36dfb7569df0064cde9dd96de142202088':raise ValueError('wrong base')
data=json.loads(manifest.read_bytes())
item,=[i for i in data['files'] if i['path']=='armsx2/armsx2-sdl']
item.update(bytes=engine.stat().st_size,sha256=sha(engine))
arm.write_bytes(engine.read_bytes())
manifest.write_text(json.dumps(data,sort_keys=True)+'\n')
for p in (arm,manifest):print(sha(p),p.relative_to(root))
