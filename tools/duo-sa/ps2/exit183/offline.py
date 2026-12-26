"""Run the existing paired-image fixture with a temporary 183 pin."""
from pathlib import Path
import re
here=Path(__file__).resolve().parent
fixture=here.parents[2]/'duolite/front-ota/pair124/replay.py'
pin=(here/'images.sha256').read_text().splitlines()[0]
if not re.fullmatch(r'[0-9a-f]{64}  DuoLite-Front-Exit183-PRIVATE-UNTESTED.img',pin):raise ValueError(pin)
src=fixture.read_text()
if '182:183' not in src:
    if src.count('181:182}')!=1 or src.count('images = {\n')!=1:raise ValueError('fixture version')
    src=src.replace('181:182}', '181:182, 182:183}').replace('images = {\n',"images = {\n    183: ('Exit183', '"+pin[:64]+"'),\n")
exec(compile(src,str(fixture),'exec'),{'__file__':str(fixture),'__name__':'__main__'})
