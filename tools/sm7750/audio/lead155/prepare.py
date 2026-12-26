"""Keep server154's buffer negotiation and drain tail fixed. Vary the lead only."""
import hashlib
from pathlib import Path
import sys
base=Path(__file__).resolve().parents[1]
tmp=Path(sys.argv[1])
def load(path,pin):
    data=(base/path).read_bytes()
    if hashlib.sha256(data).hexdigest()!=pin:raise ValueError(path)
    return data.decode()
probe=load('graph/probe.c','a5507c7cdc6220c519bf00df794c27f984ca0a7930254925be9a2dc40591ae18')
probe=probe.replace('getenv("TEST_PRIME")?960:0','atoi(argv[3])').replace('argc!=3','argc!=4')
probe=probe.replace('lead+frames+(lead?3840:0)','lead+frames+3840').replace('lead?60000:30000','40000')
probe=probe.replace('    /* Keep','    if(lead<0 || lead>960)return 2;\n    /* Keep')
(tmp/'probe.c').write_text(probe)
s=load('server154/test.py','7459ca94341185f1a098de2c97d3f601d9d79b270a4ac6ad89b15b2b1a825005')
s=s.replace('base=Path(__file__).resolve().parent.parent',f'base=Path({str(base)!r})\nsys.path.insert(0,str(base/"server154"))')
s=s.replace("str(ident),'4800'", "str(ident),'4800',os.environ['LEAD']")
s=s.replace('                    play(3)','                    # First client must be the audible cue.')
s=s.replace("            self.assertEqual(len(active),4800)", """            print('capture',gen,'lead',os.environ['LEAD'],'active',len(active),'first',active[:1],'last',active[-1:],flush=True)
            self.assertEqual(len(active),4800)""")
(tmp/'test.py').write_text(s)
