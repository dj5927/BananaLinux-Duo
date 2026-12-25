from pathlib import Path
import sys
p=Path(sys.argv[1])
s=p.read_text()
old='      if (marker("BANANA_SATURN_FPS")) event(evToggleFps);'
if s.count(old)!=1 or s.count('#include "lite-surface.h"')!=1:
    raise SystemExit("unexpected Pirry main")
s=s.replace('#include "lite-surface.h"', '#include "lite-surface.h"\n#include "fps.h"')
p.write_text(s.replace(old,'''      static unsigned fpsSequence=0;
      pirry_fps::poll(g_EnagleFPS, fpsSequence);'''))
