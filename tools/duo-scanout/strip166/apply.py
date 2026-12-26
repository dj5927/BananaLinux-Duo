"""Change only traversal order in the two pinned ARM64 rotation loops."""
from pathlib import Path
import hashlib,sys
p=Path(sys.argv[1])/'duolite-neon.h'
if hashlib.sha256(p.read_bytes()).hexdigest()!='1ba4474e71105934c3e5bfe8d7f5c67ca614beeb6dde38ae3a35a150c131662b':
    raise ValueError(p)
s=p.read_text()
for start,stop,height,width,scale in [
    ('        for(int y=0;y<960;y+=4){','        return 1;',960,540,2),
    ('    for (int y = 0; y < ph; y += 4) {','    return 1;',1920,1080,1)]:
    i=s.index(start)
    j=s.index(stop,i)
    old=s[i:j].splitlines()
    assert 'for' in old[2] and 'int x' in old[2]
    indent=start[:start.index('for')]
    loop=f"""/* Process a cache line of source columns before moving on.
 * Both dimensions and the last strip are multiples of four. */
for (int band=0; band<{height}; band+=16) {{
    for (int strip=0; strip<{width}; strip+=32) {{
        const int end=strip+32<{width} ? strip+32 : {width};
        for (int y=band; y<band+16; y+=4) {{
            uint8_t *d=(uint8_t*)out+(size_t)y*{scale}*op+strip*{scale*4};
            for (int x=strip; x<end; x+=4) {{"""
    block=''.join(indent+line+'\n' for line in loop.splitlines())
    block+=''.join('        '+line+'\n' for line in old[3:])
    block+=indent+'    }\n'+indent+'}\n'
    s=s[:i]+block+s[j:]
p.write_text(s)
