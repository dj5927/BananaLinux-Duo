"""Exercise OpenABL BLS parsing and default selection on a scratch FAT copy."""
from pathlib import Path
import subprocess as sp
import sys
import json
from dataclasses import replace
from evidence import Trial,Observation,matches

tools=Path(sys.argv[1])
disk=Path('copy.fat')
if not disk.is_file() or disk.is_symlink() or not Path.cwd().name.startswith('esp156.'):
    raise ValueError('trial156 scratch tree required')
loader='loader/loader.conf'
folder='loader/entries/'
main='banana-beta3-sm7750-shared.conf'
backup='banana-sm7750-recovery.conf'
trial='banana-trial156-b.conf'
start='banana-trial156-b+1-0.conf'
spent='banana-trial156-b+0-1.conf'
stable='banana-stable-a.conf'
def tool(name,*args):
    return sp.check_output([name,'-i',disk,*args])
def read(path):
    return tool('mtype','::/'+path)
def put(path,data):
    Path('test.payload').write_bytes(data)
    tool('mcopy','-o','test.payload','::/'+path)
    assert read(path)==data
def rename(a,b):
    data=read(folder+a)
    tool('mren','::/'+folder+a,'::/'+folder+b)
    assert read(folder+b)==data

def pick(expected,next_name='-'):
    names=sorted(Path(p).name for p in tool('mdir','-b','::/'+folder).decode().splitlines())
    assert len(names)==len(set(names)) and all(s.endswith('.conf') for s in names)
    for name in names:
        Path(name).write_bytes(read(folder+name))
    Path('loader.conf').write_bytes(read(loader))
    for order in (names,names[::-1]):
        for cmd in ([tools/'pick'],['qemu-aarch64','-cpu','cortex-a53',tools/'pick.arm']):
            result=sp.check_output([*cmd,'loader.conf',*order],text=True).split()
            if result!=[expected,next_name,'0']:raise AssertionError(result)
    print('PASS',expected,next_name,flush=True)

original=read(loader)
a=read(folder+main)
b=read(folder+backup)
candidate=read(folder+trial)
assert b'initrd /ostree/banana-beta3/trial156-b.img' in candidate
assert b'initrd /ostree/banana-beta3/initramfs-7.2.6.img' in a
pick(main)
rename(trial,start)
pick(main)
settings=original.replace(main.encode(),trial.encode())
put(loader,settings)
pick(trial,spent)
# A failed firmware rename can leave the positive count for a second attempt.
pick(trial,spent)
rename(start,spent)
pick(backup)
stable_body=b'sort-key banana-stable-a\n'+a
put(folder+stable,stable_body)
pick(stable)
rename(spent,start)
pick(trial,spent)
rename(start,spent)
pick(stable)
# Synthetic boot observations against actual FAT entries. No live success marker.
files={Path(p).name:read(folder+Path(p).name) for p in
       tool('mdir','-b','::/'+folder).decode().splitlines()}
root=json.loads(Path('lab-receipt.json').read_text())['B'][1]
old='00000000-0000-4000-8000-000000000001'
now='00000000-0000-4000-8000-000000000002'
for model,other in [('retroid-duo','retroid-duo-lite-plus'),('retroid-duo-lite-plus','retroid-duo')]:
    t=Trial(model,old,root,candidate,stable_body,settings)
    o=Observation(model,now,trial,'\\loader\\entries\\'+spent,'B',root,now,True)
    assert matches(t,o,files,read(loader))
    for change in (dict(model=other),dict(boot=old,menu_boot=old),dict(boot=''),
                   dict(menu_boot=old),dict(data_ready=False),dict(selected=main),
                   dict(count_path=''),dict(count_path=start),dict(slot='A'),dict(root='0'*64)):
        assert not matches(t,replace(o,**change),files,settings)
    for bad in ({**files,start:candidate},{**files,spent:a},{**files,stable:b},
                {k:v for k,v in files.items() if k!=spent}):
        assert not matches(t,o,bad,settings)
    assert not matches(t,o,files,original)
    print('PASS synthetic evidence',model,'15 refusals')

rename(spent,trial)
pick(trial)
put(loader,original)
pick(main)
assert read(folder+main)==a and read(folder+backup)==b and read(folder+trial)==candidate
sp.run(['fsck.fat','-n',disk],check=True)
print('PASS157')
