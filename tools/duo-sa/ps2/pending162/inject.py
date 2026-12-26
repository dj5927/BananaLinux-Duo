from pathlib import Path
import sys
work=Path(sys.argv[1])
here=Path(__file__).parent
def edit(file,old,new):
    p=work/file
    text=p.read_text()
    if text.count(old)!=1:raise ValueError(old)
    p.write_text(text.replace(old,new))
edit('selection137/probe.inc','settings.ownerPs2Ready=true;','settings.ownerPs2Ready=sys!="ps2";')
edit('entry142/pad.inc','replay.read(','replay.readMonitored(')
edit('entry142/pad.inc','                    });','                    },-1,sys=="ps2");')
probe='entry142/probe.inc'
p=work/probe
p.write_text((here/'before.inc').read_text()+p.read_text())
key='                logf("PASS entry'
edit(probe,key,(here/'after.inc').read_text()+key)
