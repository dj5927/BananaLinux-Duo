"""Build the private 150 overlay from verified immutable inputs, without installing it."""
import hashlib,subprocess,sys,tempfile
from pathlib import Path
here=Path(__file__).resolve().parent
cache=Path('/mnt/g/Duo-Front-raw-cache18')
out=Path(sys.argv[1])
digest=lambda b:hashlib.sha256(b).hexdigest()
old={}
for line in (here/'base.sha256').read_text().splitlines():
    pin,name=line.split()
    data=subprocess.check_output(['unsquashfs','-cat',cache/'root-Cadence150.squashfs',name])
    if digest(data)!=pin:raise ValueError(name)
    old[name]=data
sat,dc,sup,sa,fly=old
new={}
for k,key,pin in [(sat,'sat','74cc750bd4d105a7699a6284f6a3d8966a321f929cd0b5dab50bd1516cdf560a'),
                  (dc,'dc','c31679817e66f1a56fb8f5dc4c383b751f286850f99bc3add9262c966c575b52')]:
    new[k]=(cache/'overlap151b'/(key+'.so')).read_bytes()
    if digest(new[k])!=pin:raise ValueError(key)
def swap(s,a,b):
    if s.count(a)!=1:raise ValueError(a)
    return s.replace(a,b)
def update(k,*deps):
    s=old[k].decode()
    for d in deps:s=swap(s,digest(old[d]),digest(new[d]))
    return s
marker='/data/banana/overlap151-test'
satflag=f'''            overlap_path=Path("{marker}")
            env["BANANA_OVERLAP151"]="1" if env["BANANA_PORTRAIT135"]=="0" and overlap_path.is_file() and not overlap_path.is_symlink() else "0"
'''
anchor='            env["BANANA_PORTRAIT135"]="1" if test_path.is_file() and not test_path.is_symlink() else "0"\n'
new[sup]=swap(update(sup,sat),anchor,anchor+satflag).encode()
compile(new[sup],sup,'exec')
new[sa]=update(sa,sat,sup).encode()
dcflag=f'''export BANANA_OVERLAP151=0
if [ "$BANANA_PORTRAIT135" = 0 ] && [ -f {marker} ] && [ ! -L {marker} ]; then export BANANA_OVERLAP151=1; fi
'''
anchor='export BANANA_FLYCAST_OWNER_TEST=1'
new[fly]=swap(update(fly,dc),anchor,dcflag+anchor).encode()
for k in (fly,sa):subprocess.run(['sh','-n'],input=new[k],check=True)
with tempfile.TemporaryDirectory() as tmp:
    p=Path(tmp)/'flag'
    for case in ('missing','directory','symlink','file'):
        if case=='directory':p.mkdir()
        if case=='symlink':p.rmdir();p.symlink_to(here/'base.sha256')
        if case=='file':p.unlink();p.touch()
        for gpu in ('0','1'):
            env={'BANANA_PORTRAIT135':gpu,'BANANA_OVERLAP151':'1'}
            expected=str(int(case=='file' and gpu=='0'))
            exec(satflag.replace(marker,str(p)).replace('            ',''),dict(Path=Path,env=env))
            actual=subprocess.check_output(['sh','-c',dcflag.replace(marker,str(p))+'echo "$BANANA_OVERLAP151"'],env=dict(env,BANANA_OVERLAP151='1')).decode().strip()
            if actual!=expected or env['BANANA_OVERLAP151']!=expected:raise ValueError(case)
print('PASS 16 launcher cases')
out.mkdir()
for name in old:
    dest=out/name
    dest.parent.mkdir(parents=True,exist_ok=True)
    dest.write_bytes(new[name])
    dest.chmod(0o644 if name==sup else 0o755)
    print(digest(new[name]),name)
