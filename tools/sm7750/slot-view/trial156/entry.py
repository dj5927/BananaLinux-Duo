"""Add a non-default dual-release test entry to a disposable ESP copy."""
import gzip,hashlib,subprocess as sp,sys
from pathlib import Path
base=Path(sys.argv[1])
sys.path.insert(0,str(base/'sm155'))
# esp.py resolves its source directories relative to the build tree at import.
import os
work=Path.cwd()
os.chdir(base/'sm155')
from esp import records,members
os.chdir(work)

def read(path):
    return sp.check_output(['mtype','-i','copy.fat','::/'+path])
def put(path,data):
    Path('payload').write_bytes(data)
    sp.run(['mcopy','-n','-i','copy.fat','payload','::/'+path],check=True)
    if read(path)!=data:raise ValueError(path)
def digest(data):
    return hashlib.sha256(data).hexdigest()

loader='loader/loader.conf'
main='loader/entries/banana-beta3-sm7750-shared.conf'
recovery='loader/entries/banana-sm7750-recovery.conf'
prefix='ostree/banana-beta3/'
init=prefix+'initramfs-7.2.6.img'
keep={p:digest(read(p)) for p in [loader,main,recovery,init,prefix+'recovery-7.2.6.img',
      prefix+'vmlinuz-7.2.6','dtbs/qcom/sm7750-retroidpocket-duo.dtb',
      'dtbs/qcom/sm7750-retroidpocket-duo-lite-plus.dtb']}
assert b'default banana-beta3-sm7750-shared.conf' in read(loader).splitlines()
data=gzip.decompress(read(init))
old=members(data)
assert old['init']==(base/'sm146/boot/init23-65.arm').read_bytes()
_,start,body,end=next(r for r in records(data) if r[0]=='init')
arm=Path('init23.arm').read_bytes()
new=data[:start+54]+('%08x'%len(arm)).encode()+data[start+62:body]+arm+bytes(-len(arm)%4)+data[(end+3)&~3:]
new+=bytes(-len(new)%512)
name=prefix+'trial156-b.img'
put(name,gzip.compress(new,mtime=0))
decoded=gzip.decompress(read(name))
assert len(list(records(decoded)))==len(old) and members(decoded)==dict(old,init=arm)
entry='loader/entries/banana-trial156-b.conf'
lines=read(main).decode().splitlines()
assert lines.count('initrd /'+init)==1
lines[0]='title BananaOS 146 + 155 B PRIVATE UNTESTED'
lines[lines.index('initrd /'+init)]='initrd /'+name
put(entry,('\n'.join(lines)+'\n').encode())
assert keep=={p:digest(read(p)) for p in keep}
sp.run(['fsck.fat','-n','copy.fat'],check=True)
print('PASS extra B entry, original default, both original init archives, kernel, DTBs and options preserved')
