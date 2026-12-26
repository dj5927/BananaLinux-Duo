"""Compile the actual transition fragments with a recording library."""
from pathlib import Path
import re,sys
s=(Path(sys.argv[1])/'carts.cpp').read_text()
def one(pattern):
    match,=re.findall(pattern,s,re.S)
    return match
clock=one(r'static constexpr double cartTime[^}]+}')
start=one(r'auto startLaunch = .*?\n\s*};')
tick=one(r'if \(launchAt >= 0 && cartTime\(t - launchAt\) >= 900\).*?if \(launchAt < 0\) cued = false;')
assert s.count('cartTime(now - launchAt)')==2
print('''
#include <cassert>
#include <string>
namespace rnds {struct UI {enum {LAUNCH=2};};}
struct Recorder {
    std::string cues;
    int calls=0;
    void cue(const char *v){cues+=v;}
    void launch(int id){assert(id==7);++calls;}
};
'''+clock+'''
int main(){
    static_assert(cartTime(224)==560 && cartTime(360)==900);
    for (int step: {1,8,16,17,33,50,100,450}){
        Recorder rec;
        auto src=&rec;
        bool cued=true;
        int mView=0,launchGame=-1;
        double launchAt=-1,now=100000;
        '''+start+'''
        auto update=[&](double t){'''+tick+'''};
        for(int pass=0;pass<2;pass++){
            rec.cues.clear();
            startLaunch(7);
            assert(mView==2 && !cued && rec.cues=="ready");
            bool inserted=false;
            for(int dt=0;dt<=1000;dt+=step){
                if(dt>=224 && dt<360)inserted=true;
                update(now+dt);
                update(now+dt);
                assert(rec.calls==pass+(dt>=360));
                assert(rec.cues==(inserted?"readyinsert":"ready"));
            }
            now+=2000;
        }
    }
}
''')
