"""Test cold-start counter disagreements with the actual mixed-version BLS bodies."""
from itertools import product
from replay import inputs, ESP, ROOT, BASE, config
from resume import classify

def exercise(model,pair,lab):
    candidate,previous=pair
    hashes={k:lab[k][1] for k in pair}
    expected={}
    for key in pair:
        lines=lab[key][0].decode().splitlines()
        lines[3]='initrd /'+BASE+'mixed-'+key+'.img'
        expected[key]=('\n'.join(lines)+'\n').encode()
    version='0.8.0.116'
    base=f'lab-{model}-{candidate}'
    fallback=base+'-previous.conf'
    stable=base+'-trial.conf'
    prefix=f'{candidate} {previous} {version} {hashes[candidate]} '
    def record(n):
        return (prefix+str(n)+'\n').encode()
    def test(name,data,answer,default=stable,change=None):
        entries={fallback:expected[previous],name:expected[candidate]}
        if change: change(entries)
        try:
            result=classify(model,pair,version,hashes,entries,expected,config(default),data)
        except ValueError:
            if answer is not None: raise
        else:
            if result!=answer: raise AssertionError((result,answer))
    counted=[base+'-trial'+s for s in ('+2.conf','+1-1.conf','+0-2.conf')]
    for i,name in enumerate(counted):
        for n in range(3):
            answer=None
            if n<=i:
                if i==2: answer=('restore-previous',2)
                elif i==n: answer=('trial',i)
                else: answer=('trial-counter-ahead',i)
            test(name,record(n),answer)
        for bad in (None,b'',record(i)[:-1],record(i)+b'x',record(i).replace(
                hashes[candidate].encode(),hashes[previous].encode()),record(3)):
            test(name,bad,None)
        test(name,record(i),None,change=lambda d:d.pop(fallback))
        test(name,record(i),None,change=lambda d:d.update({stable:b'foreign'}))
        test(name,record(i),None,change=lambda d:d.update({fallback:b'wrong'}))
        test(name,record(i),None,change=lambda d:d.update({name:b'wrong'}))
    test(counted[0],None,('keep-previous',0),fallback)
    test(counted[0],record(0),('keep-previous',0),fallback)
    test(stable,None,('stable',None))
    test(stable,record(0),None)
    for n in (1,2): test(stable,record(n),('await-guard',None))
    print('PASS',model,pair,'45 cold snapshots')

if __name__=='__main__':
    lab=inputs(ESP,ROOT)
    for model,pair in product(('retroid-duo','retroid-duo-lite-plus'),('ab','ba')):
        exercise(model,pair,lab)
