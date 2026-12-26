"""Classify a cold, remounted trial snapshot. Never increase remaining boot attempts."""
import re

def require(ok):
    if not ok:
        raise ValueError('inconsistent trial snapshot')

def classify(model, pair, version, hashes, entries, expected, default, record):
    """Caller supplies trusted model, A/B root digests and exact BLS payloads.

    This is a read-only preboot decision; it cannot confirm a running guest.
    """
    require(model in ('retroid-duo','retroid-duo-lite-plus') and pair in ('ab','ba'))
    require(type(version) is str and re.fullmatch(r'[A-Za-z0-9._+-]{1,64}', version))
    require(set(hashes)==set(expected)=={'a','b'} and hashes['a']!=hashes['b'])
    for k in pair:
        require(type(hashes[k]) is str and re.fullmatch('[a-f0-9]{64}',hashes[k]))
        require(type(expected[k]) is bytes and 0<len(expected[k])<=65536)
    require(expected['a']!=expected['b'])
    candidate,old=pair
    prefix=f'lab-{model}-{candidate}'
    previous=prefix+'-previous.conf'
    trial=prefix+'-trial'
    require(len(entries)==2 and entries.get(previous)==expected[old])
    name=next(key for key in entries if key!=previous)
    require(entries[name]==expected[candidate])
    stable=trial+'.conf'
    counted=[trial+end for end in ('+2.conf','+1-1.conf','+0-2.conf')]
    require(name in counted+[stable])
    def cfg(key):
        return f'timeout 0\neditor no\ndefault {key}\n'.encode()
    def state(n):
        return f'{candidate} {old} {version} {hashes[candidate]} {n}\n'.encode()
    if default==cfg(previous):
        require(name==counted[0] and record in (None,state(0)))
        return 'keep-previous',0
    require(default==cfg(stable))
    if name==stable:
        require(record in (None,state(1),state(2)))
        return ('stable' if record is None else 'await-guard'),None
    used=counted.index(name)
    # OpenABL decrements the filename before the OS increments the record.
    # A missed OS write must never yield another try. Even if both writes
    # were missed, the exhausted filename still selects the previous slot.
    require(record in [state(n) for n in range(used+1)])
    if used==2:
        return 'restore-previous',used
    return ('trial' if record==state(used) else 'trial-counter-ahead'),used
