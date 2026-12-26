from pathlib import Path
import sys,subprocess,hashlib
cache=Path('/mnt/g/Duo-Front-raw-cache18')
out=cache/'profile169'
for kind,root,prefix in [('lite',cache/'root-Psp167.squashfs',''),('shared','sm168/A.sqfs','sm7750/ps2/')]:
    base=out/(kind+'-files')
    profile='usr/libexec/banana/'+prefix+'lite_profile.py'
    old=subprocess.check_output(['unsquashfs','-cat',root,profile])
    assert hashlib.sha256(old).hexdigest()=='8367f22564a275f785f7eeb51bd128713fe4a0cf000d5ab2a05559bba92005b2'
    new=old.replace(b"valid = {'ps2_output':",b"valid = {'fast_boot': ('true', 'false'), 'ps2_output':")
    assert new!=old
    compile(new,profile,'exec')
    for path,data in [(profile,new),('usr/bin/banana-ui',(out/kind).read_bytes())]:
        p=base/path
        p.parent.mkdir(exist_ok=True,parents=True)
        p.write_bytes(data)
        print(kind,hashlib.sha256(data).hexdigest(),path)
