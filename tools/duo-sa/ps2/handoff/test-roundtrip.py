"""Timed PS2 menu contract replay. No actual VM, ROM, input or display."""
from pathlib import Path
import runpy
import tempfile
import subprocess
import sys
import time
from statistics import median

src = Path(sys.argv[1]).resolve()
Bridge = runpy.run_path(sys.argv[2])["OwnerBridge"]
cpp = r'''
#include "armsx2-owner-menu.h"
#include "sa-owner-controls.h"
#include <cassert>
#include <iostream>
using Menu=banana::Armsx2OwnerMenu;
int main(){
    Menu menu;
    for(int pair=0;pair<8;pair++){
        for(bool pause:{true,false}){
            if(pause) assert(menu.request(0)); else assert(menu.close(0));
            menu.tick(0,true,[](const std::string& cmd){
                std::cout<<cmd<<std::flush;
                return true;
            });
            assert(!menu.editorOpen());
            std::string line;
            while(std::getline(std::cin,line)){
                banana::owner_sa::Status status;
                const auto e=banana::owner_sa::readStatus(line,status,getuid())
                    ? menu.consume(status.detail,10) : Menu::Event::None;
                if(e==Menu::Event::None){
                    assert(!menu.editorOpen());
                    std::cout<<"WAIT"<<std::endl;
                    continue;
                }
                assert(e==(pause?Menu::Event::OpenEditor:Menu::Event::Closed));
                assert(menu.editorOpen()==pause);
                std::cout<<"ACK"<<std::endl;
                break;
            }
        }
    }
}
'''
with tempfile.TemporaryDirectory() as tmp:
    d = Path(tmp)
    binary = d / "menu"
    subprocess.run(["g++","-std=c++17","-I",str(src),"-x","c++","-","-o",str(binary)],
                   input=cpp,text=True,check=True)
    results = {}
    for interval in (100,12):
        samples = []
        b = Bridge(d, d/"status", lambda message: None)
        b.admitted = True
        with subprocess.Popen([binary],stdin=subprocess.PIPE,stdout=subprocess.PIPE,text=True) as ui:
            def reply(line):
                print(line,file=ui.stdin,flush=True)
                return ui.stdout.readline().strip()
            for i in range(16):
                cmd = ui.stdout.readline().strip()
                op = "pause" if i%2==0 else "resume"
                assert cmd==f"BANANA_MENU {op.upper()} {i+1}"
                assert b.command(cmd.encode())
                b.report("running",f"BANANA_MENU {op.upper()} OK {i}")
                assert reply(b.status)=="WAIT"
                assert reply(d/"missing")=="WAIT"
                assert b.req.read_text()==f"{i+1} {op} 1\n"
                b.req.unlink()
                start = time.monotonic()
                delay = (3,8,16,24,32,41,52,76)[i//2]
                ui_at = interval
                bridge_at = 50 if interval==100 else round(b.reply_wait()*1000)
                while True:
                    tick = min(ui_at,bridge_at)
                    assert tick < 900, "no matching status acknowledgement"
                    assert tick <= 500
                    time.sleep(max(0,start+tick/1000-time.monotonic()))
                    if tick == bridge_at:
                        if tick >= delay:
                            b.res.write_text(f"{i+1} {op}_ok\n")
                        b.poll()
                        bridge_at = tick + (50 if interval==100 else round(b.reply_wait()*1000)) if b.pending else 999
                    if tick == ui_at:
                        state = reply(b.status)
                        if state=="ACK":
                            samples.append(round((time.monotonic()-start)*1000,1))
                            break
                        assert state=="WAIT"
                        ui_at += interval
            assert ui.wait(timeout=3)==0
        results[interval] = samples
        print(interval,samples,"median",median(samples))
    assert len(results[12])==len(results[100])==16
