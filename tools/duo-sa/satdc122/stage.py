"""Prepare a fresh offline overlay only. Keep private binary inputs external."""
import hashlib
import os
from pathlib import Path
import subprocess
import sys

HERE = Path(__file__).resolve().parent
SDL = 'libSDL2-2.0.so.0'
SAT = 'usr/lib/banana/owner-saturn-test/' + SDL
RUN = 'usr/libexec/banana/run-pirry-owner-test'
SUP = 'usr/libexec/banana/pirry-owner-test-supervisor.py'


def digest(data):
    return hashlib.sha256(data).hexdigest()


def files(family, suffix):
    if family not in ('lite','sm'):
        raise ValueError(family)
    rows = [line.split() for line in (HERE/(family+'.'+suffix)).read_text().splitlines()]
    result = {path: h for h, path in rows}
    if len(result) != len(rows) or any(not p.startswith('usr/') or '..' in p.split('/') for p in result):
        raise ValueError('invalid manifest')
    return result


def read(root, name, expected):
    path = root/name
    if path.resolve(strict=True) != path or not path.is_file():
        raise ValueError(name)
    data = path.read_bytes()
    if digest(data) != expected:
        raise ValueError('wrong input: '+name)
    return data


def prepare(family, root, work):
    before, candidate = files(family,'before'), files(family,'candidate')
    if before.keys()!=candidate.keys():
        raise ValueError('incomplete set')
    updates = {}
    for name in before:
        read(root, name, before[name])
        updates[name] = read(work/(family+'-overlay'), name, candidate[name])
    if family == 'lite':
        old, new = before[SAT].encode(), candidate[SAT].encode()
        if updates[RUN].count(old)!=1:
            raise ValueError('unexpected Lite SDL check')
        updates[RUN] = updates[RUN].replace(old,new)
        if updates[RUN].count(new)!=1 or updates[SUP].count(new)!=1 or updates[RUN].count(digest(updates[SUP]).encode())!=1:
            raise ValueError('inconsistent Lite pins')
    for name, data in updates.items():
        if name.endswith('.py'):
            compile(data,name,'exec')
        if data.startswith(b'#!/bin/sh'):
            subprocess.run(['sh','-n'],input=data,check=True)
        if name.startswith('usr/libexec/') and any(h.encode() in data for h in before.values()):
            raise ValueError('obsolete reference: '+name)
    return updates


def stage(family,root,work):
    if root == Path('/') or not os.path.ismount(root) or not (root/'etc/banana').is_dir():
        raise ValueError('use a disposable mounted image tree')
    if not any(row.split()[4]==str(root) and ' - overlay ' in row for row in Path('/proc/self/mountinfo').read_text().splitlines()):
        raise ValueError('overlay required')
    updates=prepare(family,root,work)
    for name,data in updates.items():
        dst=root/name
        tmp=dst.with_name(dst.name+'.new122')
        with tmp.open('xb') as out:
            out.write(data)
        tmp.chmod(0o755 if dst.stat().st_mode & 0o111 else 0o644)
        tmp.replace(dst)
        read(root,name,digest(data))
        print(digest(data),name)


if __name__ == '__main__':
    stage(sys.argv[1],Path(sys.argv[2]).resolve(strict=True),Path(sys.argv[3]).resolve(strict=True))
