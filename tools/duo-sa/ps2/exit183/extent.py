from pathlib import Path
import sys
p=Path(sys.argv[1]);s=p.read_text()
start=s.index("for end in (4096,")
end=s.index("from io import BytesIO",start)
s=s[:start]+"""size=update.stat().st_size
for end in (4096,size//2):
    assert not attempt(end)
with update.open('rb') as src:
    src.seek(size-1)
    final=src.read(1)
for value in (bytes([final[0]^1]),final):
    with target.open('r+b') as dst:
        dst.seek(size-1)
        dst.write(value)
    assert not attempt(size-1)
    assert valid()==(value==final)
assert attempt(size,short=True)
"""+s[end:]
p.write_text(s)
