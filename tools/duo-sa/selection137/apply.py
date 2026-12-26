"""Keep touch, rendering and controller navigation on enabled owner rows."""
import hashlib
from pathlib import Path
import sys

path = Path(sys.argv[1]) / 'settings_gamepanel.cpp'
if hashlib.sha256(path.read_bytes()).hexdigest() not in {
    '0641a69d324f10a05280d3aa8899cd0bc8c93ac8c0c454326c4c38d6a6277f94',
    'b7a07c22f0ee8c8952f3f6bd6efd422ac30c64b9dc4f46f9814692d6f7863576',
}:
    raise ValueError('expected Focus131 or Panel134')
s = path.read_text()
a = s.index('                const bool enabled=i==1?')
b = s.index('                const float y=',a)
s = s[:a] + '                const bool enabled=ownerRowEnabled(i,gOwnerSaCaps);\n' + s[b:]
a = s.index('                    } while(page==2 && ((gSaRow==1')
b = s.index('\n',s.index('owner_sa::Fps',a))
s = s[:a] + '                    } while(page==2 && !ownerRowEnabled(gSaRow,gOwnerSaCaps));' + s[b:]

def insert(anchor, code):
    global s
    if s.count(anchor)!=1:
        raise ValueError(anchor)
    s=s.replace(anchor,code+anchor)

insert('Settings::GameAction Settings::gameTouch(float x, float y, bool down)', '''static bool ownerRowEnabled(int row, unsigned caps)
    {
        switch(row){
            case 1: return caps & (owner_sa::Save|owner_sa::Load);
            case 4: return caps & owner_sa::Save;
            case 5: return caps & owner_sa::Load;
            case 6: return caps & (owner_sa::Fps|owner_sa::Fast);
            default: return row==0 || row==2 || row==3 || row==7;
        }
    }

    ''')
insert('                if(down){gSaDown=hit;return G_NONE;}', '''                if(!ownerRowEnabled(hit>=10?1:hit,gOwnerSaCaps))hit=-1;
''')
insert('        gOwnerSaCaps=mask;', '''        if(changed && gOwnerExitOnly && gRpgPage==2){
            // A capability change between touch edges must never trigger an action.
            gSaDown=-1;
            if(!ownerRowEnabled(gSaRow,mask))gSaRow=0;
        }
''')
path.write_text(s)
