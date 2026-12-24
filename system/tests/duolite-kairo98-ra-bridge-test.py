#!/usr/bin/env python3
"""Compile the exact patched RetroArch bridge against controlled command mocks."""
import argparse
from pathlib import Path
import subprocess,tempfile
p=argparse.ArgumentParser();p.add_argument("source",type=Path);p.add_argument("--cc",default="cc");a=p.parse_args()
s=a.source.read_text()
def fn(start):
    i=s.index(start); b=s.index("{",i); depth=1;j=b+1
    while depth:
        if s[j]=="{":depth+=1
        elif s[j]=="}":depth-=1
        j+=1
    return s[i:j]
assert 'if (banana_kairo98_no_states()) return false;' in fn("bool command_event_main_state(unsigned cmd)")
prolog=r'''
#define _GNU_SOURCE
#include <stdbool.h>
#include <assert.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#define PATH_MAX_LENGTH 4096
#define RUNLOOP_FLAG_PAUSED 1
#define RUNLOOP_FLAG_SHUTDOWN_INITIATED 2
enum { BM_CMD_INFO = 1, BM_CMD_PAUSE, BM_CMD_RESUME, BM_CMD_SAVE,
       BM_CMD_LOAD, BM_CMD_RESET, BM_CMD_ADVANCED, BM_CMD_QUIT, BM_CMD_NOSAVE };
enum {CMD_EVENT_PAUSE,CMD_EVENT_UNPAUSE,CMD_EVENT_RESET,CMD_EVENT_MENU_TOGGLE,CMD_EVENT_QUIT};
static int banana_menu_pending,banana_menu_slot,path_calls,save_calls,load_calls,toggle_calls,quit_calls,reset_calls;
static struct {struct {bool savestate_auto_save;} bools;} settings;
static struct {int flags;} runloop={1};
#define config_get_ptr() (&settings)
#define runloop_state_get_ptr() (&runloop)
static void runloop_get_savestate_path(char* path,size_t n,int slot){(void)slot;path_calls++;snprintf(path,n,"/fixture.state");}
static bool core_info_current_supports_savestate(void){return true;}
static void command_event(int cmd,void* p){(void)p;if(cmd==CMD_EVENT_MENU_TOGGLE)toggle_calls++;if(cmd==CMD_EVENT_RESET)reset_calls++;if(cmd==CMD_EVENT_QUIT){quit_calls++;runloop.flags|=RUNLOOP_FLAG_SHUTDOWN_INITIATED;}}
static bool content_save_state(const char*p,bool x){(void)p;(void)x;save_calls++;return true;}
static bool content_load_state(const char*p,bool x,bool y){(void)p;(void)x;(void)y;load_calls++;return true;}
static bool path_is_valid(const char*p){return p!=NULL;}
static void content_wait_for_save_state_task(void){}
static void content_wait_for_load_state_task(void){}
static void command_post_state_loaded(void){}
'''
tail=r'''
static void run(int op){banana_menu_pending=op;command_banana_menu_iterate();}
int main(void){
  setenv("BANANA_GAME_CORE","kairo98",1);
  setenv("BANANA_DUOLITE_KAIRO98_LOWER_READY","1",1);
  assert(banana_kairo98_no_states());settings.bools.savestate_auto_save=true;
  run(BM_CMD_INFO);run(BM_CMD_SAVE);run(BM_CMD_LOAD);run(BM_CMD_ADVANCED);
  assert(!path_calls&&!save_calls&&!load_calls&&!toggle_calls);
  run(BM_CMD_QUIT);assert(quit_calls==1&&!settings.bools.savestate_auto_save);
  run(BM_CMD_SAVE);run(BM_CMD_LOAD);run(BM_CMD_RESET);
  assert(!banana_menu_pending&&!path_calls&&!save_calls&&!load_calls&&!reset_calls);
  runloop.flags=RUNLOOP_FLAG_PAUSED;

  setenv("BANANA_GAME_CORE","np2kai",1);assert(!banana_kairo98_no_states());
  settings.bools.savestate_auto_save=true;run(BM_CMD_INFO);run(BM_CMD_SAVE);run(BM_CMD_LOAD);run(BM_CMD_ADVANCED);run(BM_CMD_QUIT);
  assert(path_calls==3&&save_calls==1&&load_calls==1&&toggle_calls==1&&settings.bools.savestate_auto_save);
  // Ordinary (non-Kairo) QUIT may be processed by the runloop before the
  // queued host command. That stale state/menu operation must never run.
  run(BM_CMD_SAVE);run(BM_CMD_LOAD);run(BM_CMD_ADVANCED);run(BM_CMD_RESET);
  assert(!banana_menu_pending&&path_calls==3&&save_calls==1&&load_calls==1&&toggle_calls==1&&!reset_calls);
  setenv("BANANA_GAME_CORE","kairo98",1);unsetenv("BANANA_DUOLITE_KAIRO98_LOWER_READY");assert(!banana_kairo98_no_states());
  puts("PASS exact Kairo98 bridge rejects state/advanced actions, ordinary cores unchanged");
}
'''
with tempfile.TemporaryDirectory(prefix="kairo-ra-bridge-") as d:
    d=Path(d); c=d/"test.c"; c.write_text(prolog+fn("static bool banana_kairo98_no_states(void)")+"\n"+fn("void command_banana_menu_iterate(void)")+tail)
    subprocess.run([a.cc,"-std=c11","-O1","-fsanitize=undefined",str(c),"-o",str(d/"test")],check=True)
    subprocess.run([str(d/"test")],check=True)
