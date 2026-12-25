"""Exercise the UI's SM7750 clock guard using fake mounts and temporary files."""
from pathlib import Path
import subprocess
import tempfile
import sys

src = Path(sys.argv[1]) / "src"
main = (src / "main.cpp").read_text()
caps = (src / "sm7750-game-caps.h").read_text()
board = caps[caps.index("inline bool board("):].split("\n}", 1)[0] + "\n}"
clock = main[main.index("static bool frontClockWritable("):main.index("struct FrontClockBoost {")]
clock += "struct FrontClockBoost {" + main.split("struct FrontClockBoost {", 1)[1].split("\n};", 1)[0] + "\n};"
assert main.count("if (allowPerf && system(") == 3
assert 'if (!sm7750caps::board(homeBoard) && !speakereq::applySaved' in main
allowed = main.split("const bool allowPerf =", 1)[1].split(";", 1)[0]
code = r'''
#include <cassert>
#include <algorithm>
#include <vector>
#include <fstream>
#include <filesystem>
#include <string_view>
#include <sys/statvfs.h>
#include <unistd.h>
int mode, probes;
int probe(const char*,struct statvfs* fs) {
    ++probes;
    fs->f_flag = mode == 0 ? ST_RDONLY : 0;
    return mode < 0 ? -1 : 0;
}
bool executable;
int check(const char*,int) {return executable ? 0 : -1;}
namespace banana::sm7750caps {
''' + board + '''
}
using namespace banana;
''' + clock.replace('statvfs("/sys",', 'probe("/sys",').replace('"/sys/', '"mock/') + '''
bool allow(const std::string& homeBoard) {
    return ''' + allowed.replace("access(", "check(") + ''';
}
int main() {
    for(auto name: {"retroid-duo","retroid-duo-lite-plus"}) {
        for(mode=-1;mode<=1;mode++) {
            executable=false;
            assert(!allow(name));
            executable=true;
            assert(allow(name)==(mode==1));
            FrontClockBoost b(name);
            assert(b.domains.size()==(mode==1?2:0));
            int before=probes;
            for(int i=0;i<120;i++)b.frame(i);
            assert(probes==before);
            if(mode!=1) assert(b.wake(120)==-1);
            else {
                for(auto& d:b.domains) assert(d.read("scaling_min_freq")=="200");
                b.idle(500);
                for(auto& d:b.domains) assert(d.read("scaling_min_freq")=="100");
            }
        }
    }
    mode=0;
    assert(allow("duolite") && allow("rgds"));
    assert(FrontClockBoost("duolite").domains.size()==2);
    assert(FrontClockBoost("rgds").domains.size()==1);
}
'''
if "/sys/" in code or "std::system(" in code:
    raise ValueError("unmocked hardware path or command")
with tempfile.TemporaryDirectory() as root:
    for i in (0, 4):
        policy = Path(root) / f"mock/devices/system/cpu/cpufreq/policy{i}"
        policy.mkdir(parents=True)
        for key, val in (("governor", "schedutil"), ("min_freq", "100"), ("max_freq", "200")):
            (policy / ("scaling_" + key)).write_text(val)
    subprocess.run(["g++","-std=c++17","-x","c++","-","-o","test"],cwd=root,
                   input=code, text=True, check=True)
    subprocess.run(["./test"],cwd=root,check=True)
print("PASS SM7750 read-only, unavailable, writable, Lite and RGDS")
