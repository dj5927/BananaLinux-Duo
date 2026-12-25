from data_mount import validate
from types import SimpleNamespace
import os
import stat

info=SimpleNamespace(st_uid=1000, st_gid=1000, st_mode=stat.S_IFDIR|0o700,
                     st_dev=os.makedev(179,4))
line='99 90 179:4 / /data rw,nosuid,nodev,noexec,relatime - exfat /dev/test rw'
validate([line],info)
cases=[[],[line,line]]+[[line.replace(a,b)] for a,b in [
    ('179:4','179:3'),(' / /data',' /sub /data'),('exfat','tmpfs'),
    ('rw,','ro,'),('nosuid,',''),('nodev,',''),('noexec,','')]]
for lines in cases:
    try:
        validate(lines,info)
    except ValueError:
        continue
    raise AssertionError(lines)
for field in ('st_uid','st_gid','st_mode'):
    bad=SimpleNamespace(**{**vars(info),field:0})
    try:
        validate([line],bad)
    except ValueError:
        continue
    raise AssertionError(field)
print('PASS session data mount and 12 rejection cases')
