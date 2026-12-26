"""Verify mixed pins against the actual old, new and rebuilt ARM64 programs."""
import hashlib
import json
from pathlib import Path
import struct
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'trial/openabl'))
from lab import check_pair

def read(root):
    return [(root/'boot'/f'init23-{n}.arm').read_bytes() for n in (65,66)]

def active(root):
    slot=root/'A.sqfs'
    with slot.open('rb') as f:
        row=[slot.stat().st_size,hashlib.file_digest(f,'sha256').hexdigest()]
    if row!=json.loads((root/'lab-receipt.json').read_bytes())['A']:
        raise ValueError('wrong source')
    return row
old,new=Path('../sm115'),Path('../sm116')
rows=[active(old),active(new)]
assert rows[0]!=rows[1]
pins=[struct.pack('<c7xQ32s',slot,size,bytes.fromhex(h)) for slot,(size,h) in zip((b'A',b'B'),rows)]
mixed=read(Path('.'))
check_pair(mixed,pins)
for pair in (read(old),read(new),[read(old)[0],mixed[1]],[mixed[0],read(new)[1]]):
    try:
        check_pair(pair,pins)
    except ValueError:
        continue
    raise AssertionError('accepted a stale init program')
print('PASS mixed 115A/116B, both factory pairs and both stale combinations rejected')
