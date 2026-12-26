"""Lab115 -> 116 on disposable regular files only. No device path or firmware writer."""
import hashlib
import os
from pathlib import Path
import shutil
import subprocess as sp
import sys
import tempfile
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from lab import inputs
from counted import need, confirmation_state

REGION=1<<30
FACTORY=Path('/mnt/g/Duo-Front-raw-cache18/Lab115.fat')
ROOT=Path.cwd()
OLD=ROOT.parent/'sm115'
ESP=ROOT/'trial.fat'
PICK=ROOT/'cut/picker'
BASE='ostree/banana-beta3/'
ACTIVE='banana-beta3-sm7750-shared.conf'
RECOVERY='banana-sm7750-recovery.conf'

def get(esp,path):
    return sp.check_output(['mtype','-i',esp,'::/'+path])
def sha(data):
    return hashlib.sha256(data).hexdigest()
def digest(file,offset,n):
    h=hashlib.sha256()
    with file.open('rb') as f:
        f.seek(offset)
        while n:
            b=f.read(min(1<<20,n))
            need(bool(b))
            h.update(b)
            n-=len(b)
    return h.hexdigest()
def save(path,data):
    with path.open('xb') as f:
        f.write(data)
        f.flush()
        os.fsync(f.fileno())
def replace(path,data):
    temp=path.with_suffix('.tmp')
    save(temp,data)
    os.replace(temp,path)
def config(name):
    return f'timeout 0\neditor no\ndefault {name}\n'.encode()
def copy_region(file,src,offset,length):
    need(file.is_file() and not file.is_symlink() and src.is_file())
    with src.open('rb') as a,file.open('r+b') as b:
        b.seek(offset)
        while length:
            block=a.read(min(1<<20,length))
            need(bool(block))
            b.write(block)
            length-=len(block)
        b.flush()
        os.fsync(b.fileno())

def run(folder,model,old,new,confirm):
    image=folder/'esp.fat'
    media=folder/'p3'
    mount=folder/'esp'
    mount.mkdir()
    entries=mount/'loader/entries'
    loader=mount/'loader/loader.conf'
    record=mount/'banana-boot-trial'
    shutil.copyfile(FACTORY,image)
    with media.open('xb') as f:
        f.truncate(2*REGION)
    a=ROOT/'A.sqfs'
    b=ROOT/'B.sqfs'
    n=a.stat().st_size
    m=b.stat().st_size
    prior=OLD/'B.sqfs'
    need(max(n,m,prior.stat().st_size)<=REGION)
    copy_region(media,a,0,n)
    copy_region(media,prior,REGION,prior.stat().st_size)
    need(digest(media,REGION,prior.stat().st_size)==old['b'][1])
    def reopen():
        if os.path.ismount(mount): sp.run(['umount',mount],check=True)
        sp.run(['mount','-t','vfat','-o','loop,nodev,nosuid,noexec,dmask=0077,fmask=0177',
                image,mount],check=True)
        need(os.path.ismount(mount) and os.major(mount.stat().st_dev)==7)
    reopen()
    prefix='lab-'+model+'-b'
    stable=prefix+'-trial.conf'
    prev=prefix+'-previous.conf'
    trial=prefix+'-trial+2.conf'
    paths={k:BASE+'mixed-'+k+'.img' for k in 'ab'}
    archives={k:get(ESP,new[k][0].decode().splitlines()[3].split()[1][1:]) for k in 'ab'}
    def entry(k):
        lines=new[k][0].decode().splitlines()
        lines[3]='initrd /'+paths[k]
        return ('\n'.join(lines)+'\n').encode()
    bodies={k:entry(k) for k in 'ab'}
    pins={key:bytes.fromhex(sha(bodies[k])) for key,k in [('trial','b'),('previous','a')]}
    kernel=sha(get(FACTORY,BASE+'vmlinuz-7.2.6'))
    initial=sha(get(FACTORY,BASE+'initramfs-7.2.6.img'))
    seen=[]
    def inventory():
        return {p.name:p.read_bytes() for p in entries.glob('*.conf')}
    def check(label,default,want):
        reopen()
        names=inventory()
        need(loader.read_bytes()==config(default))
        picks=[sp.check_output([PICK,default,*sorted(names,reverse=rev)],text=True).splitlines()
               for rev in (False,True)]
        need(picks[0]==picks[1] and picks[0][0]==want)
        selected=want if want in names else next(i for i in names if i.startswith(prefix+'-trial+'))
        k='b' if want==stable else 'a'
        need(names[selected]==(old['a'][0] if want==ACTIVE else bodies[k]))
        ram=BASE+'initramfs-7.2.6.img' if want==ACTIVE else paths[k]
        need(sha((mount/ram).read_bytes())==(initial if want==ACTIVE else sha(archives[k])))
        need(sha((mount/BASE/'vmlinuz-7.2.6').read_bytes())==kernel)
        need(digest(media,0,n)==old['a'][1]==new['a'][1])
        if k=='b': need(digest(media,REGION,m)==new['b'][1])
        seen.append(label)
        return picks[0]
    check('factory',ACTIVE,ACTIVE)
    (entries/RECOVERY).rename(mount/'old-b.hold')
    check('quarantined',ACTIVE,ACTIVE)
    copy_region(media,b,REGION,m//2)
    need(digest(media,REGION,m)!=new['b'][1])
    check('half-root',ACTIVE,ACTIVE)
    copy_region(media,b,REGION,m)
    need(digest(media,REGION,m)==new['b'][1])
    check('full-root',ACTIVE,ACTIVE)
    for k in 'ab':
        dest=mount/paths[k]
        save(dest,archives[k][:len(archives[k])//2])
        check('half-init-'+k,ACTIVE,ACTIVE)
        need(sha(dest.read_bytes())!=sha(archives[k]))
        replace(dest,archives[k])
        check('full-init-'+k,ACTIVE,ACTIVE)
        need(sha(dest.read_bytes())==sha(archives[k]))
    replace(entries/prev,bodies['a'])
    check('previous-ready',ACTIVE,ACTIVE)
    replace(loader,config(prev))
    check('previous-default',prev,prev)
    (entries/ACTIVE).rename(mount/'old-a.hold')
    check('previous-only',prev,prev)
    replace(entries/trial,bodies['b'])
    check('trial-visible',prev,prev)
    def state(attempt):
        return f'b a 0.8.0.116 {new["b"][1]} {attempt}\n'.encode()
    replace(record,state(0))
    check('trial-record',prev,prev)
    save(loader.with_suffix('.tmp'),config(stable))
    check('before-switch',prev,prev)
    os.replace(loader.with_suffix('.tmp'),loader)
    for attempt in (1,2):
        picked=check('start-'+str(attempt),stable,stable)
        need(len(picked)==2 and picked[1]==prefix+f'-trial+{2-attempt}-{attempt}.conf')
        (entries/trial).rename(entries/picked[1])
        trial=picked[1]
        expected=prev if attempt==2 else stable
        check('counter-only-'+str(attempt),stable,expected)
        need(record.read_bytes()==state(attempt-1))
        replace(record,state(attempt))
        check('counted-'+str(attempt),stable,expected)
        if confirm==attempt:
            def phase():
                return confirmation_state(model,'b',pins,attempt,inventory(),loader.read_bytes(),
                    record.read_bytes() if record.exists() else None,state(attempt))
            need(phase()=='await-rename')
            (entries/trial).rename(entries/stable)
            check('before-guard',stable,stable)
            need(phase()=='await-guard')
            record.unlink()
            check('confirmed',stable,stable)
            need(phase()=='record-cleared')
            break
    if not confirm: need(check('exhausted',stable,prev)==[prev])
    sp.run(['umount',mount],check=True)
    sp.run(['fsck.fat','-n',image],stdout=sp.DEVNULL,check=True)
    print('PASS',model,'confirmation',confirm,'checkpoints',len(seen),flush=True)

if __name__=='__main__':
    os.unshare(os.CLONE_NEWNS)
    sp.run(['mount','--make-rprivate','/'],check=True)
    old=inputs(FACTORY,OLD)
    new=inputs(ESP,ROOT)
    for model in ('retroid-duo','retroid-duo-lite-plus'):
        for attempt in (0,1,2):
            tmp=Path(tempfile.mkdtemp(dir='/dev/shm'))
            try: run(tmp,model,old,new,attempt)
            finally:
                if os.path.ismount(tmp/'esp'): sp.run(['umount',tmp/'esp'],check=True)
                shutil.rmtree(tmp)
