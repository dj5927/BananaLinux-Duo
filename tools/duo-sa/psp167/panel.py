from pathlib import Path
import sys
p=Path(sys.argv[1])
pad=p/'pad.inc'
s=pad.read_text()
assert s.count('bad|=action!=Settings::G_NONE;')==1
pad.write_text('                auto expected167=Settings::G_NONE;\n'+s.replace('bad|=action!=Settings::G_NONE;','bad|=action!=(edges?Settings::G_NONE:expected167);'))
probe=p/'probe.inc'
s=probe.read_text()
anchor='                logf("PASS entry'
assert s.count(anchor)==1
probe.write_text(s.replace(anchor,Path(__file__).with_name('panel.inc').read_text()+anchor))
