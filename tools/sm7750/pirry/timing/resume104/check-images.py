"""Read the two staged roots and exercise their exact SDL timing formats."""
from pathlib import Path
import hashlib
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from frames import summary

prefix=b'duo-frame n='
spec=b'duo-frame n=%u span_ms=%.2f presented_fps=%.2f read_ms=%.3f rotate_hud_ms=%.3f flip_ms=%.3f'
for root,lib,sha in [
    (Path(sys.argv[1]),'owner-saturn-test','96b20c0caa349a838e47370f4181094ea8a32dd9a5ec3d80cf386dd603673010'),
    (Path(sys.argv[2]),'sm7750-saturn-test','f43f7a43af9c9418da59fe5a72fe29115c799bb37e14cd25bb2ee8592c7260cd')]:
    path=root/'usr/lib/banana'/lib
    engine=path/'yabasanshiro'
    if hashlib.sha256(engine.read_bytes()).hexdigest()!=sha:
        raise ValueError(engine)
    data=(path/'libSDL2-2.0.so.0').read_bytes()
    start=data.index(prefix)
    row=data[start:data.index(b'\0',start)].rstrip(b'\n')
    if row!=spec:
        raise ValueError('unexpected SDL format')
    for n,ms,fps in [(15,3000,5),(120,2000,60),(120,2400,50)]:
        sample=row%(n,ms,fps,2.111,1.234,4.567)
        result=summary(sample)
        if result!=dict(windows=1,frames=n,window_fps=fps,read_ms=2.111,
                        rotate_hud_ms=1.234,flip_ms=4.567):
            raise ValueError(result)
    print('PASS',lib,'engine and synthetic 5/50/60 fps SDL rows')
