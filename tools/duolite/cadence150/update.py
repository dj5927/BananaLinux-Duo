"""Replace just the private frontend and the matching frontend metadata."""
from pathlib import Path
import hashlib,json,sys
root,cache=map(Path,sys.argv[1:])
ui=root/'usr/bin/banana-ui'
bf=root/'usr/bin/bananafront'
ref=root/'etc/banana/duolite-owner-bf-test.json'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
before=json.loads(ref.read_bytes())
assert before['frontend']==dict(bytes=bf.stat().st_size,sha256=sha(bf))
for path,pin in [(bf,'ad66f997665a0879c34a639383f2db8cb4edb4541644f75f5f6d6cf238ddbf85')]:
    file=cache/path.name
    if sha(file)!=pin or path.is_symlink():raise ValueError(path)
    path.write_bytes(file.read_bytes())
    assert sha(path)==pin
before['frontend']=dict(bytes=bf.stat().st_size,sha256=sha(bf))
ref.write_text(json.dumps(before,indent=2,sort_keys=True)+'\n')
