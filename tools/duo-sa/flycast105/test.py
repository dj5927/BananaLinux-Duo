"""Exercise the exact Flycast parser and both launch forms, without ROMs."""
import hashlib
import itertools
import os
from pathlib import Path
import runpy
import subprocess
import sys
import tempfile

here=Path(__file__).resolve().parent
profile, cl, compiler = map(Path,sys.argv[1:])
if hashlib.sha256(cl.read_bytes()).hexdigest()!='f24cc7b79048387b967a3c93afaec9f4e7d4f54ebce7d817f4fe98dd75fd69bc':
    raise ValueError('wrong Flycast command parser')
data=cl.read_text()
parser=data[data.index('static void parseConfigOption'):data.index('void parseCommandLine')]
code=r'''
#include "profile.h"
#include <iostream>
#include <string>
#include <cassert>
#define WARN_LOG(...) assert(false)
#define DEBUG_LOG(...)
static std::string applied;
static void setTransient(std::string section,std::string key,std::string value) {
    if (!applied.empty()) applied+=',';
    applied+=section+":"+key+"="+value;
}
'''+parser+r'''
int main() {
    char exe[]="flycast",flag[]="-config",game[]="/data/roms/dreamcast/한글 게임.chd";
    char *simple[]={exe,game,nullptr};
    assert(banana_dc::game(2,simple)==game);
    std::string line;
    while(std::getline(std::cin,line)){
        char *args[]={exe,flag,line.data(),game,nullptr};
        assert(!banana_dc::game(3,args));
        assert(!banana_dc::game(5,args));
        if (!banana_dc::game(4,args)){std::cout<<"DENY\n";continue;}
        assert(banana_dc::game(4,args)==game);
        applied.clear();
        parseConfigOption(line);
        std::cout<<applied<<'\n';
    }
}
'''
p=runpy.run_path(str(profile))
with tempfile.TemporaryDirectory() as d:
    root=Path(d)
    values=[]
    key='dreamcast/한글 게임.chd'
    for row in itertools.product(('auto','1','2','3'),('auto','0','1','2'),
                                 ('auto','on','off'),('auto','on','off')):
        fields=('resolution','frameskip','vsync','fps')
        (root/'rpg-per-game.conf').write_text(''.join(
            f'{key.encode().hex()}.{name}={v}\n' for name,v in zip(fields,row)))
        value=p['flycast_config'](p['choices'](root,key,'dreamcast'))
        if value:
            values.append(value)
    assert len(set(values))==143
    bad=['','config:rend.Resolution=1920','config:ta.skip=-1','config:ta.skip=3',
         'config:rend.vsync=1','config:rend.ShowFPS=YES','config:ta.skip=0,',
         'config:ta.skip=1,config:ta.skip=2','config:ta.skip=1,other:key=1',
         'config:ta.skip=0 ','x'*129,'config:rend.ShowFPS=yes;']
    (root/'test.cpp').write_text(code)
    exe=root/'test'
    subprocess.run([compiler,'-std=c++17','-static','-O2','-I',here,root/'test.cpp','-o',exe],check=True)
    rows=subprocess.check_output(['qemu-aarch64',exe],text=True,input='\n'.join(values+bad)+'\n',timeout=10)
    assert rows.splitlines()==values+['DENY']*len(bad)
    print('PASS default, 143 profiles, 12 malformed profiles and wrong argument counts')
