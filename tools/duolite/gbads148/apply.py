"""Match the Lite GBADS launcher's generation width to the owner and client."""
from pathlib import Path
import hashlib,sys
p=Path(sys.argv[1])
if hashlib.sha256(p.read_bytes()).hexdigest()!='d637ca95a5ee96681e62758b049325420e6d66cd5c94c8ff4a557cbccce6ff27':
    raise ValueError('unexpected run-gbads-lite')
s=p.read_text()
before='        if not v.isascii() or not v.isdecimal() or int(v)<1 or int(v)>2147483647:'
after='''        # File descriptors are signed ints. The lower transport generation is uint32_t.
        limit = 0xffffffff if name == "BANANA_GBADS_LOWER_GENERATION" else 0x7fffffff
        if not 1 <= len(v) <= 10 or not v.isascii() or not v.isdecimal() or v[0]=="0" or int(v)>limit:'''
assert s.count(before)==1
s=s.replace(before,after)
compile(s,str(p),'exec')
p.write_text(s)
