from pathlib import Path
import sys
tmp=Path(sys.argv[1])
if len(sys.argv)>2:
    p=tmp/"stage.sh"
    s=p.read_text()
    gcc,=[line for line in s.splitlines() if line.endswith(" -o init23.arm")]
    anchor='python3 -B "$2/apply.py" boot'
    assert s.count(anchor)==1
    p.write_text(s.replace(anchor,gcc.replace("init23.arm","accepted.arm")+"\n"+anchor))
    sys.exit()
p=tmp/'count.py'
s=p.read_text()
assert s.count('rename(spent,trial)')==1
p.write_text(s.split('rename(spent,trial)')[0]+Path(__file__).with_name('accept.inc').read_text())
p=tmp/'entry.py'
p.write_text(p.read_text()+"""
# Build a second initramfs using the original B init compiled before guard insertion.
accepted=Path('accepted.arm').read_bytes()
assert arm!=accepted
body2=data[:start+54]+('%08x'%len(accepted)).encode()+data[start+62:body]+accepted+bytes(-len(accepted)%4)+data[(end+3)&~3:]
body2+=bytes(-len(body2)%512)
payload=gzip.compress(body2,mtime=0)
assert members(gzip.decompress(payload))==dict(old,init=accepted)
Path('accepted.gz').write_bytes(payload)
""")
