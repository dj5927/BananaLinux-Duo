"""Offline OpenABL BLI observation checks. No EFI or disk access."""
import hashlib


def need(ok):
    if not ok:
        raise ValueError('inconsistent counted boot evidence')


def value(raw):
    # Linux efivarfs prefix and OpenABL volatile UTF-16LE ASCII identifier.
    need(isinstance(raw,bytes) and 8<=len(raw)<=516 and len(raw)%2==0)
    need(raw[:4]==b'\x06\0\0\0' and raw[-2:]==b'\0\0')
    text=raw[4:-2].decode('utf-16le', errors='strict')
    need(text.isascii() and text.isprintable())
    return text


def observe(model, candidate, before, after, selected, path, pins, starts):
    need(model in ('retroid-duo','retroid-duo-lite-plus') and candidate in ('a','b'))
    need(type(starts) is int and starts in (0,1,2))
    prefix='lab-'+model+'-'+candidate
    trial=prefix+'-trial'
    recovery=prefix+'-previous.conf'
    names=[trial+'+2.conf',trial+'+1-1.conf',trial+'+0-2.conf']
    need(set(pins)=={'trial','previous'} and pins['trial']!=pins['previous'])
    for inventory,index in ((before,starts),(after,min(starts+1,2))):
        need(set(inventory)=={names[index],recovery})
        for name,key in ((names[index],'trial'),(recovery,'previous')):
            data=inventory[name]
            need(isinstance(data,bytes) and 0<len(data)<=65536 and
                 hashlib.sha256(data).digest()==pins[key])
    if starts==2:
        need(value(selected)==recovery and path is None)
        return 'previous'
    need(value(selected)==trial+'.conf' and value(path)=='\\loader\\entries\\'+names[starts+1])
    return 'trial'
