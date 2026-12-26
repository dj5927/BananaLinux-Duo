from pathlib import Path
import tempfile,subprocess as sp
from apply import split,change
s=Path('ui142/src/main.cpp').read_text()
prefix,old,_=split(s)
runner=prefix[prefix.rindex('            auto exactCoreRunner='):]
text=r'''
#include <cassert>
#include <cstdio>
#include <string>
using S=std::string;
struct {S id;} sd;
struct {S data="/data";} o;
S run,gameCore,driverValue,deviceValue,setting;
bool pspTool,nativeKyuhachi,nativeGbads,nativeNds,liteOwnerGpu;
int reads;
S getConfValue(S path,S key,S fallback) {
    ++reads;
    if(key=="audio_driver")return driverValue;
    if(key=="audio_device")return deviceValue;
    assert(key=="core.psx");
    return path=="/etc/banana/settings.conf"?setting:fallback;
}
'''
for name,block in [('baseline',old),('candidate',change(old))]:
    text+='bool '+name+'(){\n'+runner+block+'return allowShared;}\n'
text+=r'''
int main(){
    int tests=0,before=0,after=0;
    for(auto id:{"ps2","psx","saturn"})
    for(auto cmd:{"run-retroarch foo %ROM%","run-bananafront core-x_1 %ROM%","run-ps1 %ROM%",
                  "run-retroarch ../bad %ROM%","run-retroarch  %ROM%","run-retroarch a b %ROM%",
                  "run-owner-armsx2 %ROM%","run-ps1 %ROM% extra"})
    for(auto core:{"","duckstation_test","duckstation_sa","swanstation"})
    for(auto cfg:{"","duckstation_test","duckstation_sa","pcsx"})
    for(auto driver:{"","alsa","pulse"})
    for(auto device:{"","default","hw:0"})
    for(unsigned flags=0;flags<32;++flags){
        sd.id=id;run=S("/usr/libexec/banana/")+cmd;gameCore=core;
        driverValue=driver;deviceValue=device;setting=cfg;
        pspTool=flags&1;nativeKyuhachi=flags&2;nativeGbads=flags&4;
        nativeNds=flags&8;liteOwnerGpu=flags&16;
        reads=0;bool a=baseline();int previous=reads;
        reads=0;bool b=candidate();
        assert(a==b && reads<=previous);
        if(flags || run.find("run-owner-armsx2")!=S::npos)assert(reads==0);
        before+=previous;after+=reads;++tests;
    }
    printf("PASS %d routes, config calls %d -> %d\n",tests,before,after);
}
'''
with tempfile.TemporaryDirectory(dir='/dev/shm') as d:
    src=Path(d)/'test.cpp'
    src.write_text(text)
    results=[]
    for cc,runner in [('g++',[]),(next(Path('..').glob('lite-734*/work/out/host/bin/aarch64-linux-g++')),['qemu-aarch64','-cpu','cortex-a53'])]:
        sp.run([cc,'-std=c++17','-O2','-static',src,'-o',d+'/test'],check=True)
        results.append(sp.check_output([*runner,d+'/test']))
    assert results[0]==results[1]
    print(results[0].decode())

# Run the exact parser separately from the lookup-count test.
settings=Path('ui142/src/settings.cpp').read_text()
parser=settings[settings.index('static std::string trim('):settings.index('void setConfValue(')]
bench='#include <map>\n#include <fstream>\n#include <chrono>\n#include <algorithm>\n'
bench+=text[:text.index('S getConfValue')]+parser+text[text.index('bool baseline()'):text.index('int main()')]
bench=bench.replace('/data/retroarch/retroarch.cfg','retroarch.cfg').replace('/etc/banana/settings.conf','settings.conf')
bench+='''
int main(){
    o.data=".";
    sd.id="ps2";
    run="/usr/libexec/banana/run-owner-armsx2 %ROM%";
    liteOwnerGpu=true;
    double times[2][101];
    for(int i=0;i<101;++i)for(int j=0;j<2;++j){
        int k=(i+j)%2;
        auto start=std::chrono::steady_clock::now();
        assert(!(k?candidate():baseline()));
        times[k][i]=std::chrono::duration<double,std::micro>(std::chrono::steady_clock::now()-start).count();
    }
    for(auto& t:times)std::sort(t,t+101);
    printf("ARM64 emulated PS2 preflight microseconds median %.2f -> %.2f p95 %.2f -> %.2f\\n",
        times[0][50],times[1][50],times[0][95],times[1][95]);
}
'''
with tempfile.TemporaryDirectory(dir='/dev/shm') as d:
    src=Path(d)/'bench.cpp'
    src.write_text(bench)
    sp.run([cc,'-std=c++17','-O2','-static',src,'-o',d+'/bench'],check=True)
    for name in ('settings.conf','retroarch.cfg'):
        (Path(d)/name).write_bytes(sp.check_output(['unsquashfs','-cat','/mnt/g/Duo-Front-raw-cache18/root-Route170.squashfs','etc/banana/'+name]))
    sp.run([*runner,d+'/bench'],cwd=d,check=True)
