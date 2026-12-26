"""Pass installed launcher datagrams through the actual SDL receive block in ARM64 QEMU."""
from pathlib import Path
import subprocess as sp,sys,tempfile,runpy
here=Path(__file__).resolve().parent
source=(here/'engine.py').read_text()
start=source.index('                char request[3]{};')
end=source.index('\n            }',start)
receiver=source[start:end]
with tempfile.TemporaryDirectory(dir='/dev/shm') as d:
    out=Path(d)
    wrapper=out/'receiver.cpp'
    wrapper.write_text('''
#include <sys/socket.h>
#include <cassert>
#include <cstdio>
#include <string>
#include <iostream>
enum class UIMessage { REQUEST_GAME_PAUSE };
std::string result;
void System_PostUIMessage(UIMessage m,const char *v="P"){
    assert(m==UIMessage::REQUEST_GAME_PAUSE||m==static_cast<UIMessage>(0x16701));
    result=v;
}
void receive(int control,bool playing){
''' + receiver + '''
}
int main(){
    int pair[2];
    assert(!socketpair(AF_UNIX,SOCK_DGRAM,0,pair));
    std::string line;
    while(std::getline(std::cin,line)){
        result="-";
        assert(send(pair[0],line.data()+1,line.size()-1,0)==ssize_t(line.size()-1));
        receive(pair[1],line[0]=='1');
        std::cout<<result<<"\\n";
    }
}
''')
    cc,=Path('..').glob('lite-734*/work/out/host/bin/aarch64-linux-g++')
    sp.run([cc,'-O2','-static',wrapper,'-o',out/'test'],check=True)
    launcher=out/'wrapper'
    launcher.write_bytes(sp.check_output(['unsquashfs','-cat','/mnt/g/Duo-Front-raw-cache18/root-Psp167.squashfs','usr/libexec/banana/run-owner-ppsspp']))
    translate=runpy.run_path(str(launcher))['translate167']
    valid=[translate(verb+b' '+str(n).encode(),True) for verb in (b'SAVE_STATE',b'LOAD_STATE') for n in range(1,6)]
    valid.extend([translate(b'MENU_TOGGLE',True),translate(b'FAST_FORWARD',True)])
    bad=[b'',b'L',b'S',b'L0',b'S6',b'P0',b'T0',b'Z',b'S10',b'L1X',b'T\x00',b'S1\x00',b'S12extra']
    packets=[(p,b) for p in (False,True) for b in valid+bad]
    data=b''.join((b'1' if p else b'0')+b+b'\n' for p,b in packets)
    result=sp.check_output(['qemu-aarch64','-cpu','cortex-a53',out/'test'],input=data,timeout=10).splitlines()
    assert result==[b if playing and b in valid else b'-' for playing,b in packets]
    print('PASS',len(result),'SDL receiver datagrams')
