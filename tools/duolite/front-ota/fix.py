from pathlib import Path
import sys
url='https://raw.githubusercontent.com/dj5927/BananaLinux-Duo/refs/heads/front/duo-family-20261225/ota/duolite/releases.json'
def patch(base):
    changes={
    'duolite-leaf-online':[(url.replace('front/duo-family-20261225','beta6-recovery-source'),url,1),('.direct-online-recovery-index-v1','.direct-online-front-family-v1',1)],
    'update-duolite-rgds':[('https://api.github.com/repos/dj5927/BananaLinux-Duo/releases?per_page=20',url,1),('.feed-duolite-rgds-public-v1','.feed-duolite-front-family-v1',3)]}
    planned=[]
    for name,items in changes.items():
        p=base/name
        if p.is_symlink() or not p.is_file():raise ValueError(name)
        s=p.read_text()
        for old,new,count in items:
            if s.count(old)!=count:raise ValueError((name,old,s.count(old)))
            s=s.replace(old,new)
        planned.append((p,s))
    for p,s in planned:
        temp=p.with_name(p.name+'.next')
        with temp.open('x') as f:f.write(s)
        temp.chmod(p.stat().st_mode&0o777)
        temp.replace(p)
if __name__=='__main__':
    base=Path(sys.argv[1]).resolve(strict=True)
    if base==Path('/usr/libexec/banana'):raise ValueError('scratch only')
    patch(base)
