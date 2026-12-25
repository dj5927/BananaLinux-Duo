"""SM7750 p4 session gate. The privileged parent has checked SD ancestry."""
import os
import stat


def validate(lines, info):
    rows=[line.split() for line in lines if len(line.split())>5 and line.split()[4]=='/data']
    if len(rows)!=1:
        raise ValueError('ambiguous or missing data mount')
    row=rows[0]
    marker=row.index('-',6)
    flags=set(row[5].split(','))
    if (row[3]!='/' or row[marker+1]!='exfat' or
        not {'rw','nodev','noexec','nosuid'}<=flags or 'ro' in flags or
        row[2]!=f'{os.major(info.st_dev)}:{os.minor(info.st_dev)}' or
        (info.st_uid,info.st_gid)!=(1000,1000) or
        not stat.S_ISDIR(info.st_mode) or stat.S_IMODE(info.st_mode)!=0o700):
        raise ValueError('unexpected data mount')
