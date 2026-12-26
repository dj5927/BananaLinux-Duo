from pathlib import Path
def rows(name):
    results=[line.split() for line in Path(name+'.txt').read_text().splitlines()]
    assert [int(r[0]) for r in results]==list(range(8))
    return results
old,new=rows('old'),rows('new')
for i,(_,lead,frames,digest,calls,waits) in enumerate(new):
    assert (frames,digest)==('1679','ada1ea5b'),(i,frames,digest)
    assert int(lead)==(0 if i==6 else 960),(i,lead)
    if i==0:assert calls=='1' and waits=='0'
    if i==6:assert 0<int(waits)<=11
assert old[3][2]=="0"
assert old[1][1]=='1' and old[5][1]=='959' and old[7][1]=='100'
print('PASS partial lead and retained first scroll')
