#!/usr/bin/env python3
"""Compile real upstream game_paths body and early main guard with mocked platform calls.
Pass exact patched source directory, a separate writable test output directory,
and optionally a cross compiler. This does not open a display or a ROM."""
import pathlib, subprocess, sys
src, out = map(pathlib.Path, sys.argv[1:3])
cc = sys.argv[3] if len(sys.argv) > 3 else "cc"
out.mkdir(parents=True, exist_ok=True)
p = (src / "src/paths.c").read_text()
m = (src / "src/main.c").read_text()
body = p[p.index("bool file_exists("):p.index("/* ------------------------------------------------ RetroArch's save states")]
guard = m[m.index("int main(int argc"):m.index("\n\ttrace_init();")]
assert "GBADS_BANANA_DUOLITE_COMPILE_ONLY" in body and "GBADS_BANANA_DUOLITE_COMPILE_ONLY" in guard
preamble = r'''
#include "paths.h"
#include <assert.h>
#include <stdlib.h>
#include <string.h>
#include <stdio.h>
#include <sys/stat.h>
#include <unistd.h>
#include <libgen.h>
#include <utime.h>
static bool bench_active(void){ return false; }
bool retroarch_state_dir(const Config *c,const char *r,char *o,size_t n,bool *v){ (void)c; (void)r; (void)o; (void)n; (void)v; abort(); }
'''
tests = r'''
static void write_file(const char *p, const char *s){FILE *f=fopen(p,"wb");assert(f);assert(fputs(s,f)>=0);assert(fclose(f)==0);}
static void chk(const char *p,const char*s){char b[64]={0};FILE*f=fopen(p,"rb");assert(f);assert(fgets(b,sizeof(b),f));assert(!strcmp(b,s));fclose(f);}
int main(int argc,char **argv){
    assert(argc==2);assert(chdir(argv[1])==0);
    Config c={0};GamePaths gp;
    strcpy(c.saveDir,"scoped"); strcpy(c.saveExt,"srm");strcpy(c.saveFrom,"legacy"); strcpy(c.stateDir,"states");strcpy(c.stateFolder,"retroarch");
    mkdirs("scoped");mkdirs("legacy");mkdirs("states");mkdirs("roms");
    write_file("scoped/game.srm","canonical");
    write_file("legacy/game.sav","legacy");
    write_file("roms/game.sav","beside");
    write_file("states/game.state","oldstate");
    struct utimbuf past={100,100}; assert(utime("scoped/game.srm",&past)==0);
    game_paths(&c,"roms/game.gba",&gp);
    assert(!strcmp(gp.sav,"scoped/game.srm"));assert(!strcmp(gp.quick,"states/game.quick.state"));assert(!gp.raDir[0]);
    chk("scoped/game.srm","canonical");chk("legacy/game.sav","legacy");chk("roms/game.sav","beside");chk("states/game.state","oldstate");
    assert(!file_exists("scoped/game.srm.bak"));assert(!file_exists("states/game.quick.state"));
    assert(!unlink("scoped/game.srm")); write_file("scoped/game.sav","alternate ext");
    game_paths(&c,"roms/game.gba",&gp);assert(!file_exists(gp.sav));chk("scoped/game.sav","alternate ext");
    puts("PASS: exact game_paths canonical naming, newer legacy, alternate-ext, beside-ROM, state migration blocked");
    return 0;
}
'''
(out / "paths.c").write_text(preamble+body+tests)
(out / "main.c").write_text('#include <stdio.h>\n#include <string.h>\n#define GBADS_VERSION "1.9.1"\n'+guard+'\n abort();\n}\n'.replace('abort();','return 99;'))
flags=[cc,"-std=gnu11","-O2","-DGBADS_BANANA_DUOLITE_COMPILE_ONLY=1","-I"+str(src/"src")]
if len(sys.argv)>3: flags.append("-static")
for name in ("paths","main"):subprocess.run(flags+[str(out/(name+".c")),"-o",str(out/name)],check=True)
if len(sys.argv)==3:
    test=out/"fixture";test.mkdir(exist_ok=True)
    subprocess.run([str(out/"paths"),str(test)],check=True)
    assert subprocess.check_output([str(out/"main"),"--version"],text=True).strip()=="GBA DS 1.9.1"
    assert subprocess.run([str(out/"main"),"game.gba"]).returncode==2
    print("PASS: early runtime denial before trace/SDL/config/ROM")
