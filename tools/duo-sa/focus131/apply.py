"""Apply to isolated 129 UI sources for both boards."""
from pathlib import Path
import hashlib
import sys

p = Path(sys.argv[1]) / 'settings_gamepanel.cpp'
if hashlib.sha256(p.read_bytes()).hexdigest() != 'b99b4876cb106776b07f10d3666587f65425c582ec770a33f737bceb3b5f309f':
    raise ValueError('expected step 129 panel')
s = p.read_text()
edits = [
    ('                if(hit>=3){\n                    stepGameOption(hit-3,false);',
     '''                // A completed touch and the next pad action share one selection.
                gSaRow=hit;
                if(hit>=3){
                    stepGameOption(hit-3,false);'''),
    ('} else if(hit==20 || hit==21)gRpgRow^=1<<(hit-20);',
     '''} else if(hit==20 || hit==21){
                        gSaRow=hit-20;
                        gRpgRow^=1<<gSaRow;
                    }''')]
for old, new in edits:
    if s.count(old) != 1:
        raise ValueError(old)
    s = s.replace(old,new)
p.write_text(s)
