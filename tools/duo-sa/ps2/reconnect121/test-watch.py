"""Use an actual Linux inotify watch, temporary pad event files, simulated EVIOCGBIT."""
from pathlib import Path
import subprocess
import sys
import tempfile

source = Path(sys.argv[1]).resolve()
main = (source/'main.cpp').read_text()
start = main.index('            if(monitorPs2Pad && (input.rescanDue()')
end = main.index('            pollfd fds[40];', start)
refresh = main[start:end]
code = (source/'input.cpp').read_text()
if code.count('"/dev/input') != 3:
    raise ValueError('unexpected dev paths')
with tempfile.TemporaryDirectory() as tmp:
    scratch = Path(tmp)
    text = code.replace('"/dev/input', '"./devices')
    text = text.replace('namespace banana\n{', '''
static int fake(int, unsigned long op, void *out) {
    constexpr int bits = 8*sizeof(unsigned long);
    if (op != EVIOCGBIT(EV_KEY,(KEY_MAX/bits+1)*sizeof(unsigned long))) return -1;
    static_cast<unsigned long*>(out)[BTN_DPAD_DOWN/bits] |= 1UL << (BTN_DPAD_DOWN%bits);
    return 0;
}
#define ioctl fake
namespace banana
{''', 1)
    test = r'''
#include <cassert>
#include <mutex>
#include <poll.h>
#include <sys/stat.h>
using namespace banana;
int main(){
    assert(mkdir("devices",0700)==0);
    Input input;
    struct {int width(int i=1){return i?1280:1920;} int height(){return 960;}} disp;
    struct {std::string touch;} o;
    struct {std::mutex uiLock;} worker;
    struct {int cleared=0; void ownerPadDetached(){++cleared;}} settingsView;
    bool want=false,ps2PadLost=false,monitorPs2Pad=false;
    input.open("",1280,960,1920);
    auto refresh=[&](){
''' + refresh + r'''
    };
    int fds[32];
    auto watch=[&](int expected){
        assert(input.fds(fds,32)==expected);
        pollfd p{fds[expected-1],POLLIN,0};
        assert(poll(&p,1,500)==1 && p.revents==POLLIN);
        input.read(p.fd,[](const InputEvent&){assert(false);});
    };
    for(int k=0;k<100;++k){
        auto path="devices/event"+std::to_string(k);
        int file=::open(path.c_str(),O_CREAT|O_EXCL|O_WRONLY,0600);
        assert(file>=0);
        input_event e{};e.type=EV_KEY;e.code=BTN_DPAD_DOWN;e.value=1;
        assert(write(file,&e,sizeof e)==sizeof e);
        close(file);
        watch(1);
        monitorPs2Pad=false; refresh(); assert(!want);
        monitorPs2Pad=true; refresh(); assert(want);want=false;
        assert(input.fds(fds,32)==2);
        int hits=0;
        input.read(fds[0],[&](const InputEvent& ev){
            assert(ev.key==Key::DOWN && ev.type==InputEvent::PRESS);
            ++hits;
        });
        assert(hits==1);
        assert(unlink(path.c_str())==0);
        watch(2);
        refresh(); assert(want);want=false;
        refresh(); assert(!want && input.fds(fds,32)==1);
        assert(settingsView.cleared==2*k+2);
    }
    ps2PadLost=true;
    refresh();
    assert(!ps2PadLost && want && settingsView.cleared==201);
    input.close();
}
'''
    (scratch/'watch.cpp').write_text(text+test)
    subprocess.run(['g++','-std=c++17','-O2','-I',source,'watch.cpp','-o','watch'],cwd=tmp,check=True)
    subprocess.run(['./watch'],cwd=tmp,check=True,timeout=30)
    print('PASS 100 inotify remove/attach cycles, 100 DPAD presses and fallback rescan')
