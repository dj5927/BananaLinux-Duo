#!/usr/bin/env python3
"""Compile exact private source excerpts against synthetic host mocks; no games/BIOS/device."""
import argparse,importlib.util,os,pathlib,subprocess,tempfile
p=argparse.ArgumentParser();p.add_argument('source',type=pathlib.Path);p.add_argument('sdl',type=pathlib.Path);p.add_argument('storage',type=pathlib.Path);a=p.parse_args()
def build(src,lang='c++',args=()):
    with tempfile.TemporaryDirectory() as tmp:
        path=pathlib.Path(tmp)/('test.cpp' if lang=='c++' else 'test.c');exe=path.parent/'test';path.write_text(src)
        subprocess.run(['g++' if lang=='c++' else 'gcc','-std=c++17' if lang=='c++' else '-std=gnu11','-Wall','-Wextra',str(path),'-o',str(exe)],check=True)
        subprocess.run([str(exe),*args],check=True)
emu=(a.source/'core/emulator.cpp').read_text()
start=emu.index('const int banana_platform=getGamePlatform');end=emu.index('setPlatform(banana_platform);',start)+len('setPlatform(banana_platform);')
gate=emu[start:end]
build('''#include <cassert>
#include <string>
#include <stdexcept>
constexpr int DC_PLATFORM_DREAMCAST=1;int platform=0;
struct {struct {std::string fileName,path;} content;} settings;
int getGamePlatform(const std::string&){return platform;}
std::string get_file_extension(const std::string& s){auto p=s.rfind('.');return p==s.npos?"":s.substr(p+1);}
using FlycastException=std::runtime_error;
void setPlatform(int p){assert(p==DC_PLATFORM_DREAMCAST);}
bool admitted(int p,const char *name){platform=p;settings.content.path=settings.content.fileName=name;try{'''+gate+'''return true;}catch(const FlycastException&){return false;}}
int main(){for(const char* n:{"g.cdi","g.gdi","g.chd","g.cue"}){assert(admitted(1,n));assert(!admitted(2,n));assert(!admitted(3,n));}for(const char* n:{"","g.zip","g.7z","g.elf","g.bin","g.lst"})assert(!admitted(1,n));}
''')
print('PASS exact Dreamcast-only gate, arcade platforms and unsupported media refused')
ui=(a.source/'core/ui/mainui.cpp').read_text();q=ui[ui.index('class BananaQuitReader'):ui.index('\n};',ui.index('class BananaQuitReader'))+3]
q=q.replace('"/run/banana/retroarch.cmd"','path').replace('BananaQuitReader() {','BananaQuitReader(const char *path) {')
with tempfile.TemporaryDirectory() as tmp:
    fifo=str(pathlib.Path(tmp)/'cmd');os.mkfifo(fifo)
    build('''#include <cassert>
#include <fcntl.h>
#include <unistd.h>
#include <sys/stat.h>
#include <cerrno>
#include <stdexcept>
#include <cstring>
#include <cstdio>
'''+q+'''
int main(int argc,char**argv){assert(argc==2);BananaQuitReader r(argv[1]);int f=open(argv[1],O_WRONLY|O_NONBLOCK);assert(f>=0);assert(!r.quit());const char* bad="SAVE\\nBANANA_MENU QUIT\\nAAAAAAAAAAAAAAAAAAAAQUIT\\n";write(f,bad,strlen(bad));assert(!r.quit());write(f,"QU",2);assert(!r.quit());write(f,"IT\\n",3);assert(r.quit());close(f);}
''',args=(fifo,))
print('PASS exact bounded QUIT FIFO, partial line assembly and unsupported commands refused')
panel=(a.sdl/'src/video/dummy/SDL_bananapanels.c').read_text();off=(a.sdl/'src/video/offscreen/SDL_offscreenopengles.c').read_text()
start=panel.index('static int bp_flycast_test');end=panel.index('static int bp_test_ack',start);mode=panel[start:end]
start=panel.index('if(!bp_single||bp_rotation!=270||pn->w!=1080');end=panel.index('||\n       !pixels',start);cond='('+panel[start+3:end]+')'
build('''#include <assert.h>
#include <stdlib.h>
#include <string.h>
#define SDL_getenv getenv
#define SDL_strcmp strcmp
static int bp_compact,bp_single=1,bp_rotation=270;
'''+mode+'''
static int geom(int w,int h,int gl){struct {int w,h;} p={1080,1920},*pn=&p;return !'''+cond+''';}
int main(void){setenv("BANANA_FLYCAST_OWNER_TEST","1",1);assert(bp_test_mode()&&geom(1920,1080,1));assert(!geom(1920,1080,0)&&!geom(640,480,1));bp_compact=1;assert(!geom(640,480,0));bp_compact=0;bp_rotation=90;assert(!geom(1920,1080,1));bp_rotation=270;unsetenv("BANANA_FLYCAST_OWNER_TEST");setenv("BANANA_DUCK_OWNER_TEST","1",1);assert(bp_test_mode()&&geom(1920,1080,1));}
''',lang='c')
assert 'if (!bp_on || (bp_single && bp_rotation)' in panel
assert 'if (BP_Init(&mode.w, &mode.h) < 0) {\n            return -1;' in (a.sdl/'src/video/offscreen/SDL_offscreenvideo.c').read_text()
start=off.index('int OFFSCREEN_GLES_SwapWindow');end=off.index('\n}\n',start)+3;swap=off[start:end]
build('''#include <assert.h>
#include <stdlib.h>
#include <string.h>
#include <stddef.h>
#define SDL_VIDEO_DRIVER_DUMMY 1
#define SDL_BANANA_DUOLITE 1
#define SDL_getenv getenv
#define SDL_strcmp strcmp
#define SDL_strstr strstr
#define SDL_realloc realloc
#define _THIS void *_this
typedef struct {void *egl_surface;} OFFSCREEN_Window;
typedef struct {int w,h;void *driverdata;} SDL_Window;
static int BP_read_bgra,readok,errok,phase,errors,reads,flips,swaps,flipok;
static int BP_Active(void){return 1;}
static int BP_GBM_Active(void){return 0;}
static void BP_GBM_Present(void){assert(0);}
static int SDL_EGL_SwapBuffers(void *x,void *s){(void)x;(void)s;swaps++;return 0;}
static int SDL_SetError(const char*s){(void)s;return -1;}
static const char* ext(unsigned int t){(void)t;return "";}
static unsigned int err(void){errors++;return phase==errors;}
static void pixels(int a,int b,int c,int d,unsigned int e,unsigned int f,void*g){(void)a;(void)b;(void)c;(void)d;(void)e;(void)f;(void)g;reads++;}
static void* SDL_GL_GetProcAddress(const char*s){if(!strcmp(s,"glReadPixels"))return readok?(void*)pixels:NULL;if(!strcmp(s,"glGetError"))return errok?(void*)err:NULL;return (void*)ext;}
static int BP_PresentRGBA(void*p,int w,int h){(void)p;(void)w;(void)h;flips++;return flipok?0:-1;}
'''+swap+'''
int main(void){OFFSCREEN_Window o={0};SDL_Window w={32,32,&o};setenv("BANANA_FLYCAST_OWNER_TEST","1",1);assert(OFFSCREEN_GLES_SwapWindow(0,&w)<0&&!reads&&!flips&&!swaps);readok=1;assert(OFFSCREEN_GLES_SwapWindow(0,&w)<0&&!reads&&!flips);errok=1;phase=1;errors=0;assert(OFFSCREEN_GLES_SwapWindow(0,&w)<0&&!reads&&!flips);phase=2;errors=0;assert(OFFSCREEN_GLES_SwapWindow(0,&w)<0&&reads==1&&!flips);phase=0;errors=0;assert(OFFSCREEN_GLES_SwapWindow(0,&w)<0&&reads==2&&flips==1&&!swaps);flipok=1;assert(!OFFSCREEN_GLES_SwapWindow(0,&w)&&reads==3&&flips==2&&swaps==1);}
''',lang='c')
print('PASS exact private SDL GL-only geometry, wrong modes, missing readback/GL errors/failed flip, no fallback swap')
spec=importlib.util.spec_from_file_location('store',a.storage);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
with tempfile.TemporaryDirectory() as tmp:
    root=pathlib.Path(tmp)/'data';sd=pathlib.Path(tmp)/'sd';rom=root/'roms/dreamcast/test.chd';rom.parent.mkdir(parents=True);rom.write_bytes(b'SYNTHETIC')
    try:m.prepare(rom,root,sd);raise AssertionError('missing fake firmware accepted')
    except ValueError:pass
    b=root/'bios/dc';b.mkdir(parents=True);boot=b/'dc_boot.bin';flash=b/'dc_flash.bin';boot.write_bytes(b'B'*2097152);flash.write_bytes(b'F'*131072)
    work=m.prepare(rom,root,sd);assert (work/'data/flycast/dc_boot.bin').read_bytes()==boot.read_bytes();f=work/'data/flycast/dc_nvmem.bin';f.write_bytes(b'N'*131072);assert m.prepare(rom,root,sd)==work and f.read_bytes()==b'N'*131072 and flash.read_bytes()==b'F'*131072
    other=root/'roms/dreamcast/arcade.zip';other.write_bytes(b'X')
    try:m.prepare(other,root,sd);raise AssertionError('arcade archive accepted')
    except ValueError:pass
    # Deterministic concurrent creation just before actual renameat2: the new
    # writer's file must survive, with no temp file left behind.
    import ctypes,signal
    dest=work/'data/flycast/race.bin';real_cdll=ctypes.CDLL
    class RaceRename:
        def __call__(self,oldfd,old,newfd,new,flags):
            fd=os.open(os.fsdecode(new),os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600,dir_fd=newfd)
            with os.fdopen(fd,'wb') as out:out.write(b'R'*131072)
            fn=real_cdll(None,use_errno=True).renameat2;fn.argtypes=self.argtypes;fn.restype=self.restype
            return fn(oldfd,old,newfd,new,flags)
    class RaceLibrary:
        renameat2=RaceRename()
    m.ctypes.CDLL=lambda *args,**kwargs:RaceLibrary()
    try:
        try:m.seed(flash,dest,131072);raise AssertionError('concurrent file replaced')
        except ValueError:pass
    finally:m.ctypes.CDLL=real_cdll
    assert dest.read_bytes()==b'R'*131072 and not list(dest.parent.glob('.seed-*'))
    pipe=work/'fake-firmware';os.mkfifo(pipe)
    signal.alarm(3)
    try:
        try:m.seed(pipe,dest.parent/'fifo.bin',131072);raise AssertionError('FIFO accepted')
        except ValueError:pass
    finally:signal.alarm(0)
    link=work/'config/flycast';link.rmdir();outside=pathlib.Path(tmp)/'outside';outside.mkdir();link.symlink_to(outside,target_is_directory=True)
    try:m.prepare(rom,root,sd);raise AssertionError('profile symlink accepted')
    except ValueError:pass
    assert not list(outside.iterdir())
print('PASS synthetic private storage copy, missing firmware refusal, retained flash preserved, no legacy write')
print('PASS actual no-overwrite race, FIFO nonblocking rejection, profile symlink refusal')
