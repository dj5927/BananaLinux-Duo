"""Compare the completed Lite dashboard replay against the reviewed Pad59 outputs."""
from pathlib import Path
import sys
old,new=Path(sys.argv[1]),Path(sys.argv[2])
for kind in ('menu','hat','button','stick'):
    for lang in ('ko','en'):
        name=kind+'-'+lang
        a=old/name
        b=new.with_name(new.name+'-'+name)
        expected={p.name for p in a.glob('*.png')}
        if len(expected)!=35 or expected!={p.name for p in b.glob('*.png')}:
            raise ValueError(name+' incomplete')
        for key in sorted(expected)+['data/rpg-per-game.conf']:
            if (a/key).read_bytes()!=(b/key).read_bytes():raise ValueError((name,key))
        print('PASS',name,len(expected),'screens and game settings')
