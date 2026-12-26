"""Generate private Pirry candidates from the two FPS61 main sources."""
import hashlib
from pathlib import Path


def checked(path, digest):
    data = Path(path).read_bytes()
    if hashlib.sha256(data).hexdigest() != digest:
        raise ValueError(path)
    return data.decode()


def replace(text, before, after):
    if text.count(before) != 1:
        raise ValueError(before)
    return text.replace(before, after)


def main(path, shared):
    text = checked(path, '598e30e962c1981c04d8c69516508bf875ed986e90d578e5306a95540c53deca'
                   if shared else 'df563300f19986c53f3831f157d8f50a1321a364213eaac85423a44ec123c2bd')
    text = replace(text, '#define YUI_LOG printf',
                   'extern "C" void BananaSaturnResumed();\n#define YUI_LOG printf')
    text = replace(text, 'Uint32 last_check = SDL_GetTicks() - 16;',
                   'bool lowerPaused = false;\n  Uint32 last_check = SDL_GetTicks() - 16;')
    return replace(text, 'if (pause && access(pause,F_OK) == 0) { SDL_Delay(10); continue; }',
                   '''if (pause && access(pause,F_OK) == 0) {
        lowerPaused = true;
        SDL_Delay(10);
        continue;
      }
      if (lowerPaused) {
        BananaSaturnResumed();
        lowerPaused = false;
      }''')


def limiter(path):
    text = checked(path,'fa91610fe571ab2d3f88be7f3e47e43e5b09dbce19feb4f4d8d8d67b5094a4d1')
    return replace(text, 'void frameSkipAndLimit() {', '''// The UI thread never writes VDP timing state. Only the limiter consumes
// the resume edge, including builds with asynchronous VBlank processing.
static unsigned bananaResume = 0;
extern "C" void BananaSaturnResumed() {
  __atomic_store_n(&bananaResume, 1u, __ATOMIC_RELEASE);
}

void frameSkipAndLimit() {
  if (__atomic_exchange_n(&bananaResume, 0u, __ATOMIC_ACQUIRE)) {
    framecount = 0;
    onesecondticks = 0;
    lastticks = YabauseGetTicks();
    skipnextframe = 0;
    framestoskip = 0;
    return;
  }''')


def markers(text):
    """A window spanning the lower menu includes wall time while paused."""
    text = replace(text, '        lowerPaused = true;',
                   '        if (!lowerPaused) fprintf(stderr, "duo-frame-break pause\\n");\n'
                   '        lowerPaused = true;')
    return replace(text, '        BananaSaturnResumed();',
                   '        BananaSaturnResumed();\n'
                   '        fprintf(stderr, "duo-frame-break resume\\n");')
