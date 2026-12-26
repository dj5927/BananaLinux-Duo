"""Check emitted shuffles in the actual SDL functions, including the old four-row loop."""
from pathlib import Path
import re,subprocess
cache=Path('/mnt/g/Duo-Front-raw-cache18')
objdump=next(Path('..').glob('lite-734*/work/out/host/bin/aarch64-linux-objdump'))
for engine in ('sat','dc'):
    for build in ('strip166','pairs179'):
        path=cache/build/(engine+'.so')
        text=subprocess.check_output([objdump,'-d','--disassemble=bp_single_pixels',path],text=True)
        rows=[(int(m[1],16),m[2],m[3]) for m in re.finditer(r'^\s*([0-9a-f]+):\s+[0-9a-f]+\s+(\S+)\s+([^\n]*)',text,re.M)]
        ops=[row for row in rows if row[1] in ('zip1','zip2')]
        assert len(ops)==(18 if build=='strip166' else 20)
        half=ops[:-8]
        assert sum('.2d' in args for _,_,args in ops[-8:])==4
        if build=='strip166':
            assert sum('.2d' in args for _,_,args in half)==4
            # Four iterations over rows[4] in the pinned original.
            assert any(op=='b.ne' and half[-1][0]<pc<half[-1][0]+48 and
                       half[-3][0]<int(args.split()[0],16)<=half[-2][0] for pc,op,args in rows)
            count=len(half)-2+4*2
        else:
            assert all('.4s' in args for _,_,args in half)
            assert not any(op.startswith('b.') for pc,op,_ in rows if half[0][0]<pc<half[-1][0])
            count=len(half)
        print(engine,build,count,'ZIP per 4x4 block',count*240*135,'per half-size frame')
