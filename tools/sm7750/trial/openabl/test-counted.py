"""Drive the upstream host picker, FAT16 renames and RGDS trial fixture."""
from pathlib import Path
import hashlib
import os
import shutil
import subprocess
import sys
import tempfile
from counted import observe, need, confirmation_state


def wire(text):
    return b'\x06\0\0\0'+text.encode('utf-16le')+b'\0\0'


def reject(*args):
    try:
        observe(*args)
    except ValueError:
        return
    raise AssertionError('accepted inconsistent BLI evidence')


def run(root,model,pair,picker,runner,confirm,lab=None):
    image=root/'esp.fat'
    esp=root/'esp'
    esp.mkdir()
    (root/'sm7750-test.lock').touch()
    with image.open('xb') as f:
        f.truncate(1026048*512)
    subprocess.run(['mkfs.fat','-F','16','-s','16','-n','LABCOUNT',image],
                   check=True,stdout=subprocess.DEVNULL)
    prefix='lab-'+model+'-'+pair[0]
    trial=prefix+'-trial'
    previous=prefix+'-previous.conf'
    entries=esp/'loader/entries'
    record=esp/'banana-boot-trial'
    digest='ab'*32
    version='0.8.0.41'
    bodies={key:f'title Lab {model} {slot}\nlinux /fixture/{slot}/Image\ninitrd /fixture/{slot}/initrd\n'.encode()
            for key,slot in zip(('trial','previous'),pair)}
    if lab:
        bodies=dict(zip(("trial","previous"),(lab[slot][0] for slot in pair)))
        digest=lab[pair[0]][1]
    pins={k:hashlib.sha256(v).digest() for k,v in bodies.items()}

    def mount():
        subprocess.run(['mount','-t','vfat','-o','loop,nodev,nosuid,noexec,dmask=0077,fmask=0177',
                        image,esp],check=True)
        need(os.path.ismount(esp) and os.major(esp.stat().st_dev)==7)

    def close():
        subprocess.run(['umount',esp],check=True)

    def inventory():
        return {p.name:p.read_bytes() for p in entries.iterdir()}

    mount()
    entries.mkdir(parents=True)
    (entries/(trial+'+2.conf')).write_bytes(bodies['trial'])
    (entries/previous).write_bytes(bodies['previous'])
    config=esp/'loader/loader.conf'
    config.write_text(f'timeout 0\neditor no\ndefault {trial}.conf\n')
    record.write_text(f'{pair[0]} {pair[1]} {version} {digest} 0\n')
    close()
    for n in range(3):
        mount()
        before=inventory()
        need(record.read_text()==f'{pair[0]} {pair[1]} {version} {digest} {n}\n')
        default=config.read_text().splitlines()[-1].split()
        need(default==["default",trial+".conf"])
        args=[picker,default[1]]
        picked=subprocess.check_output(args+sorted(before),text=True).splitlines()
        need(picked==subprocess.check_output(args+sorted(before,reverse=True),text=True).splitlines())
        selected=wire(picked[0])
        path=None
        if len(picked)==2:
            old=next(k for k in before if k!=previous)
            (entries/old).rename(entries/picked[1])
            path=wire('\\loader\\entries\\'+picked[1])
        close()
        mount()
        after=inventory()
        evidence=[model,pair[0],before,after,selected,path,pins,n]
        need(observe(*evidence)==('trial' if n<2 else 'previous'))
        for idx,bad in ((0,'retroid-duo' if model.endswith('plus') else 'retroid-duo-lite-plus'),
                        (1,pair[1]),(3,{**after,previous:b'wrong'}),(4,selected[:-2]),
                        (4,b'\x07'+selected[1:]),(4,wire('unrelated.conf')),
                        (5,None if n<2 else wire('stale')),(7,(n+1)%3)):
            altered=evidence.copy()
            altered[idx]=bad
            reject(*altered)
        if n<2:
            reject(model,pair[0],before,before,selected,path,pins,n)
            reject(model,pair[0],before,after,selected,wire('\\wrong'),pins,n)
            cmd=runner+[pair,version,digest,'start','0','11000','0','0',pair[0],'ok',str(n),'fat-fixture']
            need(subprocess.check_output(cmd,cwd=root,text=True).strip()==f'start {n}')
            if n==confirm:
                poll=runner+[pair,version,digest,'poll',str(n),'11101','0','0',pair[0],'ok',str(n),'fat-fixture']
                prepare=poll.copy()
                prepare[-3]='prepare-confirm'
                need(subprocess.check_output(prepare,cwd=root,text=True).strip()=='ready')
                expected=f'{pair[0]} {pair[1]} {version} {digest} {n+1}\n'.encode()
                def state(snapshot, body, cfg):
                    return confirmation_state(model,pair[0],pins,n+1,snapshot,cfg,body,expected)
                def rejected(snapshot, body, cfg):
                    try:
                        state(snapshot,body,cfg)
                    except ValueError:
                        return
                    raise AssertionError('accepted inconsistent confirmation')
                close()
                mount()
                pending=inventory()
                cfg=config.read_bytes()
                need(state(pending,record.read_bytes(),cfg)=='await-rename')
                rejected(pending,None,cfg)
                rejected(pending,expected[:-1],cfg)
                (entries/picked[1]).rename(entries/(trial+'.conf'))
                close()
                mount()
                stable=inventory()
                need(stable=={trial+'.conf':bodies['trial'],previous:bodies['previous']})
                need(subprocess.check_output(args+sorted(stable),text=True).splitlines()==[trial+'.conf'])
                need(state(stable,record.read_bytes(),config.read_bytes())=='await-guard')
                rejected({**stable,**pending},expected,cfg)
                rejected({**stable,previous:b'wrong'},expected,cfg)
                rejected(stable,expected,cfg.replace(b'default ',b'default wrong-'))
                rejected(stable,expected+b' ',cfg)
                need(subprocess.check_output(poll,cwd=root,text=True).strip()=='confirmed')
                close()
                mount()
                need(not record.exists() and inventory()==stable)
                need(state(inventory(),None,config.read_bytes())=='record-cleared')
                close()
                break
        close()
    subprocess.run(['fsck.fat','-n',image],check=True,stdout=subprocess.DEVNULL)
    print('PASS',model,pair,'confirmation '+str(confirm+1) if confirm>=0 else 'exhausted: recovery selected')


if __name__=='__main__':
    os.unshare(os.CLONE_NEWNS)
    subprocess.run(['mount','--make-rprivate','/'],check=True)
    lab=None
    if sys.argv[1]=="--lab":
        from lab import inputs
        lab=inputs(Path(sys.argv[2]),Path(sys.argv[3]))
        del sys.argv[1:4]
    picker=str(Path(sys.argv[1]).resolve())
    runner=[str(Path(a).resolve()) if '/' in a else a for a in sys.argv[2:]]
    for model in ('retroid-duo','retroid-duo-lite-plus'):
        for pair,confirm in [(p,c) for p in ('ab','ba') for c in (-1,0,1)]:
            folder=Path(tempfile.mkdtemp(dir='/dev/shm'))
            try:
                run(folder,model,pair,picker,runner,confirm,lab)
            finally:
                if os.path.ismount(folder/'esp'):
                    subprocess.run(['umount',folder/'esp'],check=True)
                shutil.rmtree(folder)
