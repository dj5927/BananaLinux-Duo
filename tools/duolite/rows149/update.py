"""Replace just the two private renderers and the matching frontend metadata."""
from pathlib import Path
import hashlib,json,sys
root,cache=map(Path,sys.argv[1:])
ui=root/'usr/bin/banana-ui'
bf=root/'usr/bin/bananafront'
ref=root/'etc/banana/duolite-owner-bf-test.json'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
before=json.loads(ref.read_bytes())
assert before['frontend']==dict(bytes=bf.stat().st_size,sha256=sha(bf))
for path,pin in [(ui,'98cd3b85f797168195bacb1e260e70a5f9cff165586e78ebb07365afd1ddb3f0'),
                 (bf,'48fb2818663071146344a0aeb301826a8f8d1553bbac2ca889e7b0b54ec9dd36')]:
    file=cache/path.name
    if sha(file)!=pin or path.is_symlink():raise ValueError(path)
    path.write_bytes(file.read_bytes())
    assert sha(path)==pin
before['frontend']=dict(bytes=bf.stat().st_size,sha256=sha(bf))
ref.write_text(json.dumps(before,indent=2,sort_keys=True)+'\n')
