"""Build the private 166 overlay from verified immutable inputs, without installing it."""
import hashlib,subprocess,sys
from pathlib import Path
here=Path(__file__).resolve().parent
cache=Path('/mnt/g/Duo-Front-raw-cache18')
out=Path(sys.argv[1])
digest=lambda b:hashlib.sha256(b).hexdigest()
old={}
for line in (here.parent/"flip152/files.sha256").read_text().splitlines():
    pin,name=line.split()
    data=subprocess.check_output(['unsquashfs','-cat',cache/'root-Lead165.squashfs',name])
    if digest(data)!=pin:raise ValueError(name)
    old[name]=data
sat,dc,sup,sa,fly=old
new={}
for k,key,pin in [(sat,'sat','32c6ee6f7340de47b791a34a550d0407a5ae2f79237a73ba46b25d5feef1b354'),
                  (dc,'dc','ea85a9fbd9002a24287d9b461c128971f710ba6fdde23eed927b50057b0ce1ef')]:
    new[k]=(cache/"strip166"/(key+'.so')).read_bytes()
    if digest(new[k])!=pin:raise ValueError(key)
def swap(s,a,b):
    if s.count(a)!=1:raise ValueError(a)
    return s.replace(a,b)
def update(k,*deps):
    s=old[k].decode()
    for d in deps:s=swap(s,digest(old[d]),digest(new[d]))
    return s
new[sup]=update(sup,sat).encode()
compile(new[sup],sup,'exec')
new[sa]=update(sa,sat,sup).encode()
new[fly]=update(fly,dc).encode()
for k in (fly,sa):subprocess.run(['sh','-n'],input=new[k],check=True)
out.mkdir()
for name in old:
    dest=out/name
    dest.parent.mkdir(parents=True,exist_ok=True)
    dest.write_bytes(new[name])
    dest.chmod(0o644 if name==sup else 0o755)
    print(digest(new[name]),name)
