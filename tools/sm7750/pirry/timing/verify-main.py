from pathlib import Path
import shlex,subprocess,sys,re

src, main=map(Path,sys.argv[1:])
build=src.resolve()/'banana-build/src/retro_arena'
d=build/'CMakeFiles/yabause-retro-arena.dir'
flags=[arg for line in (d/'flags.make').read_text().splitlines() if line.startswith('CXX_') for arg in shlex.split(line.split(' = ',1)[1])]
cc=shlex.split((d/'link.txt').read_text())[:2]
if 'SM7750' in main.read_text():
    flags.extend(['-DBANANA_SM7750_OWNER_TEST','-std=c++17'])
text=subprocess.check_output([*cc,*flags,'-I'+str(build),'-I'+str(src.resolve()/'yabause/src/retro_arena'),'-E','-P',main.resolve()],cwd=build,text=True)
for pattern in (r'yinit\.sh2coretype\s*=\s*3;',r'&SH2Dyn,',r'yinit\.vidcoretype\s*=\s*1;',r'YabThreadSetAffinityRaw\(0xFu\);',r'pirry_fps::poll\('):
    if not re.search(pattern,text):
        raise SystemExit(f'missing {pattern}')
print('PASS SH2 core 3, SH2Dyn, video core 1, FPS handler and legacy mask call site')
