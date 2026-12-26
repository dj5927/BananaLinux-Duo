"""Patch the Lite menu worker, leaving direct and shared-board backends alone."""
from pathlib import Path
import hashlib,sys
p=Path(sys.argv[1])/'sound.cpp'
if hashlib.sha256(p.read_bytes()).hexdigest()!='bdf882c6492722c4f133a6d48499f5e66c68a78a2c6d541424470d11ed3609f1':
    raise ValueError(p)
s=p.read_text()
def change(a,b):
    global s
    if s.count(a)!=1:raise ValueError(a)
    s=s.replace(a,b)
change('if (notReadySince == Clock::time_point{}) notReadySince = now;', '''// A silent prime can already be near its timeout when the
                // first physical key arrives. Retries retain the original queuedAt.
                if (frontClient && next) notReadySince = firstRequest;
                else if (notReadySince == Clock::time_point{}) notReadySince = now;''')
change('cv.wait_for(l, std::chrono::milliseconds(40), [this] { return stop || closeNow; });','''const bool quick = frontClient && queued &&
                        Clock::now() - queuedAt < std::chrono::milliseconds(120);
                    cv.wait_for(l, std::chrono::milliseconds(quick ? 5 : 40), [&] {
                        return stop || closeNow ||
                            (frontClient && queued && queuedAt != firstRequest);
                    });''')
p.write_text(s)
