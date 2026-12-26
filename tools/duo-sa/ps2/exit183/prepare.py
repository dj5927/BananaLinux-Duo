from pathlib import Path
import subprocess as sp, sys, tempfile
here=Path(__file__).resolve().parent
src=here.parent/'native182'
cache=Path('/mnt/g/Duo-Front-raw-cache18')
for label,script,pins,root in [
 ('lite','stage.py','files.sha256',cache/'root-Native182.squashfs'),
 ('shared','shared.py','shared.sha256','sm182/A.sqfs')]:
    s=(src/script).read_text()
    with tempfile.TemporaryDirectory(dir='/dev/shm') as d:
        for row in (src/pins).read_text().splitlines():
            digest,member=row.split()
            p=Path(d)/member
            p.parent.mkdir(exist_ok=True,parents=True)
            with p.open('wb') as f:sp.run(['unsquashfs','-cat',root,member],stdout=f,check=True)
            import re
            field='arm' if member.endswith('armsx2-sdl') else 'manifest'
            s,count=re.subn("sha\\("+field+"\\)!='[a-f0-9]{64}'","sha("+field+")!='"+digest+"'",s)
            assert count==1
        (here/script).write_text(s)
        result=sp.check_output([sys.executable,here/script,d,cache/'exit183-r2'/(label+'.arm')])
        (here/pins).write_bytes(result)
