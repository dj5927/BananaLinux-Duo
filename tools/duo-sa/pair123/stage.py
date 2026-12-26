"""Exact 122 -> 123 private overlay. Keep presenter, A/B updater and libraries intact."""
from pathlib import Path
import hashlib,json,os,sys,tempfile

PINS={
    'lite': ('owner-gpu-test','812c8c1883c4facbb156277980f35b3d51d4f50ed546670e5abbffe81b721bf5',
             'aba0b689ec3614726d30eea566440fbcb96e3aaee2691464ec7c4ba4463cdf00',
             'e8c8175b2006ede7be8ad2889e7ce9aaad413f9dfafa7651a017562e1b08ef21'),
    'sm': ('sm7750-ps2-test','1203b09e656dba77e4a9ef896ca434b5eccb395ca8c6e9eaead346017419ada3',
           'e2394ca171b04321ba43779418f8859c633164e30458f85b5cdd402f709bce85',
           '16c97a0e1e64d1aaa76fbde9a9b7e981b21456acd5a90dc157b7a240ef209043')
}
PEEL={
    'runtime/peel':('50ea85a037bd8920ec2d24e412aeded2441812a0915377e6960dab72423b76f4',
                    '60cecebf6a24ac6b3ffedf8f71ef8903c93ba074f7f5224f234e09a71fd1d305'),
    'runtime/peel-runtime.json':('95a662a4c4ceba868bb01df292ff1d4187bea99609f5436c0c4be7f1b08bb95f',
                                 'cc84597b084e16f8602cd0a2f7640ffad82121400a878f20822f70833de242fe')
}


def require(ok,msg):
    if not ok:
        raise ValueError(msg)


def checked(path,pin):
    require(path.resolve(strict=True)==path and path.is_file(),path)
    data=path.read_bytes()
    require(hashlib.sha256(data).hexdigest()==pin,path)
    return data


def peel(base,idx):
    for rel,pins in PEEL.items():
        checked(base/rel,pins[idx])
    info=json.loads((base/'runtime/peel-runtime.json').read_bytes())
    require(info['release']=='v0.3.1-duolite.4' and info['board']=='duolite' and
            info['update_channel'] is None and info['system_mesa'] is True,'Alpha 04 only')
    require(len(info['sha256'])==40,'file count')
    for rel,digest in info['sha256'].items():
        require((base/rel).resolve().is_relative_to(base),rel)
        checked(base/rel,digest)
    return info['sha256']


def prepare(root,family,work):
    folder,manifest,old,new=PINS[family]
    lib=root/'usr/lib/banana'
    base=lib/folder
    engine='armsx2/armsx2-sdl'
    path=base/'armsx2-owner-manifest.json'
    doc=json.loads(checked(path,manifest))
    original=checked(base/engine,old)
    item,=[entry for entry in doc['files'] if entry['path']==engine]
    require(item['sha256']==old and item['bytes']==len(original),'old engine')
    payload=checked(work/(family+'2')/'armsx2-sdl',new)
    checked(work/(family+'-first')/'armsx2-sdl',new)
    checked(work/(family+'2')/'GSHeadlessPresent.cpp','7bfe5800bbb124089cab4f8a0aaf42f4d74e4228fcbfdfff201524195008284c')
    item.update(bytes=len(payload),sha256=new)
    updates={base/engine:payload,path:(json.dumps(doc,sort_keys=True)+'\n').encode()}
    if family=='lite':
        src=work/'peel-duolite'
        dst=lib/'peel-duolite'
        before,after=peel(dst,0),peel(src,1)
        require({k for k in before.keys()|after.keys() if before.get(k)!=after.get(k)}=={'runtime/peel'},'unexpected Peel change')
        for name,pins in PEEL.items():
            updates[dst/name]=checked(src/name,pins[1])
    return updates


def stage(root,family,work):
    require(root!=Path('/') and any(row.split()[4]==str(root) and ' - overlay ' in row
            for row in Path('/proc/self/mountinfo').read_text().splitlines()),'private overlay required')
    for path,data in prepare(root,family,work).items():
        mode=path.stat().st_mode & 0o777
        require(mode in (0o644,0o755),path)
        with tempfile.NamedTemporaryFile(dir=path.parent,delete=False) as f:
            f.write(data)
        os.chmod(f.name,mode)
        os.replace(f.name,path)
        digest=hashlib.sha256(data).hexdigest()
        checked(path,digest)
        print(digest,path.relative_to(root))


if __name__=='__main__':
    stage(Path(sys.argv[1]).resolve(strict=True),sys.argv[2],Path(sys.argv[3]).resolve(strict=True))
