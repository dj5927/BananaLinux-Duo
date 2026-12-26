"""Compare the content, ownership and mode of every entry, including links."""
from pathlib import Path
import sys,os,json,hashlib,stat
from stage import prepare,require,peel


def sha(path):
    with path.open('rb') as f:
        return hashlib.file_digest(f,'sha256').hexdigest()


def tree(base):
    result={}
    for p in base.rglob('*'):
        s=p.lstat()
        if stat.S_ISREG(s.st_mode):
            value=sha(p)
        elif stat.S_ISLNK(s.st_mode):
            value=os.readlink(p)
        else:
            value=s.st_rdev
        result[p.relative_to(base)]=(s.st_uid,s.st_gid,s.st_mode,value)
    return result


root,old,family,work,build=sys.argv[1:]
root,old,work,build=map(Path,(root,old,work,build))
updates=prepare(old,family,work)
expected=set()
for path,data in updates.items():
    rel=path.relative_to(old)
    require((root/rel).read_bytes()==data,rel)
    expected.add(rel)
if family=='lite':
    peel(root/'usr/lib/banana/peel-duolite',1)
    folder=Path('etc/banana')
    expected.update(folder/n for n in ('release','version','front-variant','private-ota-identity.json'))
    receipt=build/'lite123/source.json'
    identity=json.loads((root/folder/'private-ota-identity.json').read_bytes())
    require(sha(receipt)==identity['source_receipt_sha256'],'receipt mismatch')
    for name in ('release','version'):
        require((root/folder/name).read_text()==identity['release']+'\n'=='0.8.0.123-beta7\n',name)
    delta=json.loads(receipt.read_bytes())['delta']
    for p in updates:
        rel=p.relative_to(old)
        require(delta[str(rel)]==sha(root/rel),rel)
before,after=tree(old),tree(root)
require(before.keys()==after.keys(),'changed paths')
changed={p for p in before if before[p]!=after[p]}
require(changed==expected,sorted(changed^expected)[:10])
require(all(before[p][:3]==after[p][:3] for p in changed),'permissions')
print('PASS',family,len(before),'entries and',len(changed),'exact changes')
