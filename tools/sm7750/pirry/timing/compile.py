from pathlib import Path
import subprocess as sp
import sys
import shlex

src,cc=map(Path,sys.argv[1:])
flags=(src/'banana-build/src/CMakeFiles/yabause.dir/flags.make').read_text().splitlines()
opts=[opt for line in flags if line.startswith('C_') for opt in shlex.split(line.split(' = ',1)[1])]
base=[cc,*opts,'-I'+str(src/'yabause/src'),'-I'+str(src/'banana-build/src')]
sp.run([*base,'-c','sndsdl.c','-o','sndsdl.o'],check=True)
sp.run([*base,'-UNDEBUG','check.c','-o','check','-lSDL2','-lm'],check=True)
sp.run([*base,'-UNDEBUG','negotiation.c','-o','negotiation','-lSDL2','-lm'],check=True)
