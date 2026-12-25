"""Compile a scheduler-managed Pirry thread backend and relink the audio62 variant."""
from pathlib import Path
import shlex, subprocess as sp, sys, hashlib

src, main, audio, strip, dump = [Path(p).absolute() for p in sys.argv[1:]]
work=src/'banana-build/src'
target=work/'retro_arena'
obj=work/'CMakeFiles/yabause.dir'
cmd=shlex.split((target/'CMakeFiles/yabause-retro-arena.dir/link.txt').read_text())
origin=src/'yabause/src/thr-linux.cpp'
if hashlib.sha256(origin.read_bytes()).hexdigest()!='da6a1639e4fa039601dd34cf203a62bc780e52071b63d50016d8bd85cb626587':
    raise SystemExit('unexpected Pirry thread source')
s=origin.read_text()
a=s.index('void YabThreadSetCurrentThreadAffinityMask(int mask)')
b=s.index('int getCpuId()',a)
s=s[:a]+'''// Inherit the parent CPU set on Retroid. Fixed four-core board masks
// exclude higher-capacity CPUs. Keep the API for existing engine objects.
void YabThreadSetCurrentThreadAffinityMask(int) {}
extern "C" void YabThreadSetAffinityRaw(unsigned int) {}

'''+s[b:]
if 'sched_setaffinity' in s:
    raise SystemExit('unexpected additional CPU assignment')
Path('thr-linux.cpp').write_text(s)
flags=[opt for line in (obj/'flags.make').read_text().splitlines() if line.startswith('CXX_') for opt in shlex.split(line.split(' = ',1)[1])]
sp.run(cmd[:2]+flags+['-I'+str(src/'yabause/src'),'-I'+str(work),'-c','thr-linux.cpp','-o','threads.o'],check=True)
cmd[cmd.index('-o')+1]=str(Path('pirry').absolute())
cmd[cmd.index('CMakeFiles/yabause-retro-arena.dir/main.cpp.o')]=str(main)
i=cmd.index('../libyabause.a')
cmd[i:i]=[str(audio),str(Path('threads.o').absolute())]
sp.run(cmd,cwd=target,check=True)
for name in ('YabThreadSetAffinityRaw','YabThreadSetCurrentThreadAffinityMask'):
    def instructions(f):
        import re
        text=sp.check_output([dump,'--disassemble='+name,f],text=True)
        return re.findall(r'^\s*[0-9a-f]+:\s+[0-9a-f]{8}\s+(\S+)',text,re.M)
    old=instructions(obj/'thr-linux.cpp.o')
    new=instructions('pirry')
    if 'bl' not in old or new!=['ret']:
        raise SystemExit(f'{name}: unexpected object {old} -> {new}')
    print('PASS',name,len(old),'instructions -> ret')
sp.run([strip,'-o','engine','pirry'],check=True)
