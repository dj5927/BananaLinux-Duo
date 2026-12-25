from pathlib import Path
import shlex,subprocess as sp,hashlib,tempfile,sys
original=Path(sys.argv[1]).resolve()
ui=original/'ui'
commands=[shlex.split(l) for l in (original/'rebuild.sh').read_text().splitlines()]
cc,link=commands[0],commands[-1]
def run(args):sp.run(args,cwd=ui,check=True)
with tempfile.TemporaryDirectory() as td:
    t=Path(td)
    def build(target):
        link[link.index('-o')+1]=str(t/'ui')
        run(link)
        run([cc[0].removesuffix('g++')+'strip','-o',str(target),str(t/'ui')])
        print(hashlib.sha256(target.read_bytes()).hexdigest())
    build(t/'control')
    if (t/'control').read_bytes()!=(original/'banana-ui').read_bytes():raise ValueError('different control')
    obj=t/'sound.o'
    run(cc[:cc.index('-MMD')]+['-DBANANA_ALSA','-c','-o',str(obj),str(Path('ui/src/sound.cpp').resolve())])
    index,=[i for i,arg in enumerate(link) if arg.endswith('/sound-a1.o')]
    link[index]=str(obj)
    build(Path('banana-ui').resolve())
