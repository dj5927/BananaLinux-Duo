from pathlib import Path
import statistics
for name in ('old','new'):
    rows=[line.split() for line in Path(name+'.txt').read_text().splitlines()]
    assert [int(r[0]) for r in rows]==[0,1,2,3,4,5,5,5,5,5]
    for n,count,digest,ms in rows:
        if n in ('2','3','4') or (name=='old' and n=='1'):assert count=='0'
        else:assert count=='1679' and digest==rows[0][2]
    print('PASS',name,'early-route median ms',statistics.median(int(r[3]) for r in rows if r[0]=='5'))
