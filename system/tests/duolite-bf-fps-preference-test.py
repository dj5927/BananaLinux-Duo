#!/usr/bin/env python3
"""Compile actual startup FPS selection; legacy frontend remains off."""
from pathlib import Path
import argparse,subprocess,tempfile
p=argparse.ArgumentParser();p.add_argument("source",type=Path);p.add_argument("--cc",default="cc");p.add_argument("--qemu",default="");a=p.parse_args()
text=a.source.read_text()
i=text.index("static bool frontend_initial_fps(void)");j=text.index("\n}",i)+2
assert "show_fps=frontend_initial_fps();" in text[text.index("void frontend_init("):]
fixture=r'''
#define _GNU_SOURCE
#include <stdbool.h>
#include <stdlib.h>
#include <string.h>
#include <assert.h>
#include <stdio.h>
'''
tail=r'''
int main(void) {
    unsetenv("BANANAFRONT_DUOLITE_PORTRAIT");unsetenv("BANANAFRONT_START_FPS");
    assert(!frontend_initial_fps());
    setenv("BANANAFRONT_START_FPS","1",1);assert(!frontend_initial_fps());
    setenv("BANANAFRONT_DUOLITE_PORTRAIT","1",1);assert(frontend_initial_fps());
    setenv("BANANAFRONT_START_FPS","0",1);assert(!frontend_initial_fps());
    setenv("BANANAFRONT_START_FPS","true",1);assert(!frontend_initial_fps());
    unsetenv("BANANAFRONT_START_FPS");assert(!frontend_initial_fps());
    puts("PASS actual BananaFront FPS initial preference, stale/invalid/legacy excluded");
}
'''
with tempfile.TemporaryDirectory(prefix="bf-fps-pref-") as d:
    d=Path(d);src=d/"fixture.c";src.write_text(fixture+text[i:j]+tail);exe=d/"fixture"
    flags=["-static","-mcpu=cortex-a73"] if a.qemu else ["-fsanitize=undefined"]
    subprocess.run([a.cc,"-std=c11","-O2",*flags,str(src),"-o",str(exe)],check=True)
    run=[a.qemu,"-cpu","cortex-a72",str(exe)] if a.qemu else [str(exe)]
    subprocess.run(run,check=True)
