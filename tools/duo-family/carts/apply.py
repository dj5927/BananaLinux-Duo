"""Apply to the isolated Duo UI source only, before compiling carts.o."""
from pathlib import Path
import hashlib
import sys

p=Path(sys.argv[1])/'carts.cpp'
if hashlib.sha256(p.read_bytes()).hexdigest()!='687a8551b801dfd036da347de43b62b2c30e772e9fb39d6c9657deb74753a47d':
    raise ValueError('unreviewed CartMenu source')
s=p.read_text()
def change(old,new):
    global s
    if s.count(old)!=1: raise ValueError(old)
    s=s.replace(old,new)
change('namespace banana\n{','''namespace banana
{
    // Preserve the original paths on both panels, using Pixel's launch deadline.
    static constexpr double cartTime(double elapsed) { return elapsed * (900.0 / 360.0); }''')
change('launchAt = now;', '''launchAt = now;
            cued = false;
            src->cue("ready");''')
change('t - launchAt >= 900','cartTime(t - launchAt) >= 900')
change('t - launchAt >= 560','cartTime(t - launchAt) >= 560')
change('(now - launchAt) / 560.0','cartTime(now - launchAt) / 560.0')
change('(now - launchAt) / 1000.0','cartTime(now - launchAt) / 1000.0')
tmp=p.with_suffix('.new92')
with tmp.open('x') as f: f.write(s)
tmp.replace(p)
