#!/usr/bin/env python3
"""Compile actual extracted owner-only refused legacy flip branch (no DRM)."""
import pathlib,subprocess,sys,tempfile
s=pathlib.Path(sys.argv[1]).read_text()
start=s.index("static bool BananaOwnerRejectedSwap(")
end=s.index("static bool KMSDRM_GLES_SwapWindowLegacy(",start)
latch=s[start:end]
start=s.index("            const int saved_errno = errno;",end)
end=s.index("            SDL_LogError",start)
branch=s[start:end]
code=r'''
#include <stdbool.h>
#include <stdlib.h>
#include <string.h>
#include <stdio.h>
#include <assert.h>
#include <errno.h>
typedef struct {int unused;} SDL_VideoDevice;
typedef struct {int unused;} SDL_Window;
typedef struct {
    void *gs,*bo,*next_bo;
    bool (*swap_window)(SDL_VideoDevice *,SDL_Window *);
} W;
#define SDL_getenv getenv
#define SDL_strcmp strcmp
static void *released;
static int released_count;
static bool SDL_SetError(const char *fmt,...){assert(fmt);return false;}
static void KMSDRM_gbm_surface_release_buffer(void *gs,void *bo){assert(gs);released=bo;released_count++;}
'''+latch+'''
static bool simulate(W *windata,int ret) {
    (void)ret;
'''+branch+'''
    return true;
}
int main(void) {
    int front=1,rejected=2,gs=3;
    W w={&gs,&front,&rejected,NULL};
    setenv("BANANA_OWNER_GPU_SA_LEASE","duolite-gles-v1",1);
    errno=EBUSY;
    assert(!simulate(&w,-1));
    assert(w.bo==&front && !w.next_bo && released==&rejected && released_count==1);
    assert(w.swap_window && !w.swap_window(NULL,NULL));
    assert(released_count==1 && w.bo==&front);
    W same={&gs,&front,&front,NULL};
    assert(!simulate(&same,-1) && same.bo==&front && released_count==1);
    unsetenv("BANANA_OWNER_GPU_SA_LEASE");
    W stock={&gs,&front,&rejected,NULL};
    assert(simulate(&stock,-1) && stock.next_bo==&rejected && stock.swap_window==NULL && released_count==1);
    setenv("BANANA_OWNER_GPU_SA_LEASE","other",1);
    assert(simulate(&stock,-1) && stock.next_bo==&rejected && released_count==1);
    puts("PASS extracted SDL3 private refused legacy flip retains accepted front, releases only rejected buffer, latches failure; stock unchanged");
}
'''
with tempfile.TemporaryDirectory() as t:
    p=pathlib.Path(t)/"test.c";p.write_text(code)
    exe=p.with_suffix("")
    subprocess.run(["cc","-std=gnu11","-Wall","-Wextra","-Werror",str(p),"-o",str(exe)],check=True)
    subprocess.run([str(exe)],check=True)
