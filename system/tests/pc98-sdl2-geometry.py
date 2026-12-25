#!/usr/bin/env python3
"""Exercise the actual patched selector and strict present checks without DRM."""
import pathlib,subprocess,sys,tempfile
s=pathlib.Path(sys.argv[1]).read_text()
start=s.index('    {\n        const char *logical = SDL_getenv("SDL_BANANA_TOP_LOGICAL");')
end=s.index('\n#endif',start)
selector=s[start:end]
start=s.index('static int bp_test_mode(void)');end=s.index('static int bp_test_ack',start)
mode=s[start:end]
start=s.index('    if(!bp_single||bp_rotation!=270||pn->w!=1080');end=s.index('||\n       !pixels',start)
condition='('+s[start+7:end]+')'
program='''#include <assert.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#define SDL_getenv getenv
#define SDL_strcmp strcmp
static int bp_compact,bp_single=1,bp_rotation=270;
static int select_compact(void){bp_compact=0;
'''+selector+'''
return bp_compact; invalid_lease:return -1;}
'''+mode+'''
static int geometry(int w,int h,int gl){struct {int w,h;} panel={1080,1920},*pn=&panel;
return !'''+condition+''';}
int main(void){
unsetenv("SDL_BANANA_TOP_LOGICAL");unsetenv("BANANA_KYUHACHI_LITE_SESSION");
assert(select_compact()==0&&!bp_test_mode());
const char *keys[]={"BANANA_GBADS_OWNER_TEST","BANANA_DUCK_OWNER_TEST","BANANA_SATURN_OWNER_TEST"};
for(int j=0;j<3;j++){setenv(keys[j],"1",1);assert(bp_test_mode());assert(geometry(1920,1080,0)&&geometry(1920,1080,1));assert(!geometry(640,480,0));unsetenv(keys[j]);}
setenv("SDL_BANANA_TOP_LOGICAL","640x480",1);assert(select_compact()==-1);
setenv("BANANA_KYUHACHI_LITE_SESSION","wrong",1);assert(select_compact()==-1);
setenv("BANANA_KYUHACHI_LITE_SESSION","kyuhachi-lite-private-v1",1);assert(select_compact()==1&&bp_test_mode());
assert(geometry(640,480,0)&&!geometry(640,480,1)&&!geometry(1920,1080,0));
bp_rotation=90;assert(!geometry(640,480,0));bp_rotation=270;bp_single=0;assert(!geometry(640,480,0));
setenv("SDL_BANANA_TOP_LOGICAL","800x600",1);assert(select_compact()==-1);
puts("PASS exact compact selector and GBADS/Duck/Saturn strict geometry; no compact GL, wrong session, wrong rotation or dual output");}
'''
with tempfile.TemporaryDirectory() as tmp:
    src=pathlib.Path(tmp)/'geometry.c';out=pathlib.Path(tmp)/'geometry';src.write_text(program)
    subprocess.run(['cc','-std=gnu11','-Wall','-Wextra','-Werror',str(src),'-o',str(out)],check=True)
    subprocess.run([str(out)],check=True)
