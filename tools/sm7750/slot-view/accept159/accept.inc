# Disposable FAT only. Successful boot observations are synthetic.
accepted='ostree/banana-beta3/accepted159-b.img'
pending='loader/accepted159.pending'
archive='loader/spent159.saved'
image=Path('accepted.gz').read_bytes()
guard='ostree/banana-beta3/trial158-b.img'
assert candidate.count(guard.encode())==1
entry=candidate.replace(guard.encode(),accepted.encode())
assert entry!=candidate and read(guard)!=image
def ready():
    snapshot={Path(p).name:read(folder+Path(p).name) for p in
              tool('mdir','-b','::/'+folder).decode().splitlines()}
    return (matches(t,o,snapshot,read(loader)) and snapshot.get(main)==a and
            snapshot.get(backup)==b and read(accepted)==image and read(pending)==entry)

put(accepted,image[:-1])
put(pending,entry)
assert not ready()
pick(stable)
put(accepted,image)
put(pending,candidate)
assert not ready()
pick(stable)
put(pending,entry)
assert ready()
pick(stable)
tool('mren','::/'+folder+spent,'::/'+archive)
assert read(archive)==candidate
pick(stable)
assert read(accepted)==image and read(pending)==entry and read(loader)==settings
tool('mren','::/'+pending,'::/'+folder+trial)
assert read(folder+trial)==entry and read(accepted)==image
pick(trial)
pick(trial)
assert not ready()
put(loader,original)
pick(main)
assert read(folder+main)==a and read(folder+backup)==b
sp.run(['fsck.fat','-n',disk],check=True)
print('PASS159 separate accepted B and explicit rollback')
