"""Read the audit receipts and print only board, inventory counts and policy."""
import json,sys
from pathlib import Path
base=Path(sys.argv[1])
slots=[]
for slot in 'AB':
    rows=json.loads((base/(slot+'.json')).read_text())
    assert sorted(r['model'] for r in rows)==['retroid-duo','retroid-duo-lite-plus']
    for r in rows:
        assert r['active_features']==['gpu'] and r['physical_tested'] is False
        assert len(r['modules'])==29 and len(r['firmware'])==19
        print(slot,r['model'],'gpu-only',len(r['modules']),'modules',len(r['firmware']),'firmware')
    slots.append(rows)
assert slots[0]==slots[1], 'recovery inventory differs'
