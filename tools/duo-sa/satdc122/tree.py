"""Compare the complete file sets between private candidates and 121."""
from stage import files
import hashlib,json,os,stat,sys
from pathlib import Path


def sha(path):
    with path.open('rb') as f:
        return hashlib.file_digest(f,'sha256').hexdigest()


def walk(root):
    values={}
    for p in root.rglob('*'):
        s=p.lstat()
        if stat.S_ISREG(s.st_mode):
            content=sha(p)
        elif stat.S_ISLNK(s.st_mode):
            content=os.readlink(p)
        else:
            content=s.st_rdev
        values[str(p.relative_to(root))]=(s.st_uid,s.st_gid,s.st_mode,content)
    return values


family=sys.argv[1]
base,new,work=map(Path,sys.argv[2:])
before,after=walk(base),walk(new)
expected=set(files(family,'candidate'))
if family=='lite':
    etc=new/'etc/banana'
    expected.update('etc/banana/'+n for n in ('version','release','front-variant','private-ota-identity.json'))
    record=work/'lite122/source.json'
    identity=json.loads((etc/'private-ota-identity.json').read_bytes())
    if identity['source_receipt_sha256']!=sha(record) or identity['release']!='0.8.0.122-beta7':
        raise ValueError('receipt mismatch')
    for name in ('version','release'):
        if (etc/name).read_text()!=identity['release']+'\n':
            raise ValueError('stale version')
    delta=json.loads(record.read_bytes())['delta']
    for name in files(family,'candidate'):
        if delta[name]!=sha(new/name):
            raise ValueError(name)
diff={n for n in before.keys()|after.keys() if before.get(n)!=after.get(n)}
if diff!=expected:
    raise ValueError(sorted(diff^expected)[:12])
print('PASS',family,len(after),'entries, exact',len(diff),'changes, unchanged BananaFront and PS2')
