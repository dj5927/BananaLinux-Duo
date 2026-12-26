# SPDX-License-Identifier: Zlib
import sys,subprocess
from pathlib import Path
here=Path(__file__).resolve().parent
subprocess.run([sys.executable,'-B',here.parent/'overlap151/apply.py',sys.argv[1]],check=True)
p=Path(sys.argv[1])/'src/video/dummy/SDL_bananapanels.c'
s=p.read_text()
def replace(a,b):
    global s
    if s.count(a)!=1:raise ValueError(a)
    s=s.replace(a,b)
anchor='static int bp_test_ack('
replace(anchor,(here/'meter.h').read_text()+anchor)
replace('n>0&&banana_test_flip_event(buf,','n>0&&event152(buf,')
replace('    if(deferred && token>1)return 0;', '''    ++meter152.submitted;
    if(deferred && token>1)return 0;''')
if Path(sys.argv[1]).name=='sat':
    replace('    if(gl) {\n        static Uint64 first,', '    if(gl && !deferred) {\n        static Uint64 first,')
p.write_text(s)
