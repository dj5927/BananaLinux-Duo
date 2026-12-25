// SPDX-License-Identifier: MIT
#include "qt-parent-diagnostic.h"
#include "qt-parent-contract.h"
#include "qt-parent-process.h"
#include "duo-easyrpg-owner.h"
#include "kms.h"
#include "input.h"
#include <sys/statvfs.h>
#include <sys/random.h>
#include <sys/mman.h>
#include <poll.h>
#include <time.h>
#include <filesystem>
#include <array>
#include <vector>
#include <algorithm>

namespace banana::qt_parent {
namespace {
constexpr const char* marker="/etc/banana/duolite-private-qt-widget-test";
constexpr const char* weston="/usr/bin/weston";
constexpr const char* module="/usr/lib/weston/banana-parent-capture.so";
constexpr const char* kiosk="/usr/lib/weston/kiosk-shell.so";
constexpr const char* backend="/usr/lib/libweston-14/headless-backend.so";
constexpr const char* capturePeer="/usr/libexec/banana/qt-weston-capture-peer";
constexpr const char* widget="/usr/libexec/banana/qt-widget-diagnostic";
constexpr const char* generationMarker="duolite-private-qt-widget-test-v1\n";
double ms(clockid_t clock=CLOCK_MONOTONIC) {
    timespec t{};if(clock_gettime(clock,&t))return -1;
    return t.tv_sec*1000.0+t.tv_nsec/1.e6;
}
struct Fd {
    int n=-1;
    ~Fd(){reset();}
    Fd()=default;Fd(const Fd&)=delete;Fd& operator=(const Fd&)=delete;
    void reset(int f=-1){if(n>=0)close(n);n=f;}
    operator int() const{return n;}
};
bool ownedFile(const char* path,bool executable,const char* exact=nullptr) {
    Fd f;f.reset(open(path,O_RDONLY|O_CLOEXEC|O_NOFOLLOW|O_NONBLOCK));
    struct stat s{};struct statvfs v{};
    if(f.n<0||fstat(f,&s)||!S_ISREG(s.st_mode)||s.st_uid||s.st_gid||s.st_nlink!=1||
       fstatvfs(f,&v)||!(v.f_flag&ST_RDONLY))return false;
    unsigned mode=s.st_mode&07777;
    if(exact) {
        char b[96]{};size_t len=strlen(exact);
        return mode==0444&&len<sizeof b&&s.st_size==(off_t)len&&
               read(f,b,sizeof b)==(ssize_t)len&&!memcmp(b,exact,len);
    }
    return s.st_size>0&&(executable?mode==0755:(mode==0644||mode==0755));
}
bool ordinaryRootDir(const char* path) {
    struct stat s{};
    return !lstat(path,&s)&&S_ISDIR(s.st_mode)&&!s.st_uid&&!s.st_gid&&!(s.st_mode&0022);
}
bool pair(Fd& a,Fd& b,int type) {
    int f[2];if(socketpair(AF_UNIX,type|SOCK_CLOEXEC,0,f))return false;
    a.reset(f[0]);b.reset(f[1]);return true;
}
bool readFrame(int fd,const bq_geometry& g,std::vector<uint32_t>& pixels) {
    if(!bq_memfd_ok(fd,&g))return false;
    size_t count=g.bytes;uint8_t* p=reinterpret_cast<uint8_t*>(pixels.data());
    size_t at=0;while(at<count){
        ssize_t n=pread(fd,p+at,count-at,static_cast<off_t>(at));
        if(n<0&&errno==EINTR)continue;
        if(n<=0)return false;
        at+=static_cast<size_t>(n);
    }
    return bq_memfd_ok(fd,&g);
}
std::string hex(const std::array<uint8_t,16>& a) {
    static const char* d="0123456789abcdef";std::string s;
    for(uint8_t v:a){s+=d[v>>4];s+=d[v&15];}return s;
}
uint32_t selected(Key k) {
    switch(k){
    case Key::UP:return BQ_KEY_UP;case Key::DOWN:return BQ_KEY_DOWN;
    case Key::LEFT:return BQ_KEY_LEFT;case Key::RIGHT:return BQ_KEY_RIGHT;
    case Key::A:return BQ_KEY_CONFIRM;case Key::X:return BQ_KEY_TAB;
    case Key::Y:return BQ_KEY_BACKTAB;default:return 0;
    }
}
struct Session {
    Fd authServer,authChild,input,childInput,frame,childFrame,mem,logFd,nullFd;
    Child server,peer,app;
    Wire wire;std::string runtime,generation,logPath;
    struct stat runtimeId{};
    bool created=false;
    std::vector<std::string> baseEnv() const {
        const auto& g=wire.geometry();
        return {"PATH=/usr/bin:/bin","LANG=C.UTF-8","HOME="+runtime,
                "XDG_RUNTIME_DIR="+runtime,"XDG_CONFIG_HOME="+runtime,"XDG_CACHE_HOME="+runtime,
                "BANANA_QT_PARENT_PID="+std::to_string(getpid()),"BANANA_QT_GENERATION="+generation,
                "BANANA_QT_WIDTH="+std::to_string(g.width),"BANANA_QT_HEIGHT="+std::to_string(g.height)};
    }
    bool make(uint32_t w,uint32_t h) {
        std::array<uint8_t,16> gen{};
        if(getrandom(gen.data(),gen.size(),GRND_NONBLOCK)!=(ssize_t)gen.size()||!wire.init(w,h,gen)||
           !ordinaryRootDir("/run")||!ordinaryRootDir("/run/banana"))return false;
        generation=hex(gen);runtime="/run/banana/qt-"+generation;logPath=runtime+".log";
        if(mkdir(runtime.c_str(),0700))return false;
        created=true;
        if(lstat(runtime.c_str(),&runtimeId)||!S_ISDIR(runtimeId.st_mode)||runtimeId.st_uid||
           runtimeId.st_gid||(runtimeId.st_mode&07777)!=0700)return false;
        logFd.reset(open(logPath.c_str(),O_WRONLY|O_CREAT|O_EXCL|O_CLOEXEC|O_NOFOLLOW,0600));
        nullFd.reset(open("/dev/null",O_RDONLY|O_CLOEXEC|O_NOFOLLOW));
        if(logFd.n<0||nullFd.n<0)return false;
        if(!pair(authServer,authChild,SOCK_STREAM)||!pair(input,childInput,SOCK_SEQPACKET)||
           !pair(frame,childFrame,SOCK_SEQPACKET)||!bq_passcred(input)||!bq_passcred(childInput)||
           !bq_passcred(frame)||!bq_passcred(childFrame))return false;
        mem.reset(static_cast<int>(syscall(SYS_memfd_create,"banana-qt-frame",MFD_CLOEXEC|MFD_ALLOW_SEALING)));
        if(mem.n<0||ftruncate(mem,wire.geometry().bytes)||
           fcntl(mem,F_ADD_SEALS,F_SEAL_GROW|F_SEAL_SHRINK|F_SEAL_SEAL)<0||!bq_memfd_ok(mem,&wire.geometry()))return false;
        ExecPlan wplan{weston,{weston,"--backend=headless","--renderer=pixman","--shell=kiosk",
            "--socket=wayland-banana-qt","--width="+std::to_string(w),"--height="+std::to_string(h),
            "--scale=1","--transform=normal","--no-config","--modules=banana-parent-capture.so","--idle-time=0"},
            baseEnv(),{authServer.n,childInput.n}};
        wplan.env.push_back("BANANA_QT_AUTHORITY_FD="+std::to_string(authServer.n));
        wplan.env.push_back("BANANA_QT_INPUT_FD="+std::to_string(childInput.n));
        server.pid=spawnPrepared(wplan,nullFd,logFd);
        authServer.reset();childInput.reset();
        if(server.pid<=0)return false;
        ExecPlan pplan{capturePeer,{capturePeer},baseEnv(),{authChild.n,childFrame.n,mem.n}};
        pplan.env.push_back("BANANA_QT_CAPTURE_FD="+std::to_string(authChild.n));
        pplan.env.push_back("BANANA_QT_FRAME_CONTROL_FD="+std::to_string(childFrame.n));
        pplan.env.push_back("BANANA_QT_FRAME_FD="+std::to_string(mem.n));
        peer.pid=spawnPrepared(pplan,nullFd,logFd);
        authChild.reset();childFrame.reset();
        return peer.pid>0;
    }
    bool launchWidget() {
        struct stat s{};
        if(app.pid>0||lstat((runtime+"/wayland-banana-qt").c_str(),&s)||
           !S_ISSOCK(s.st_mode)||s.st_uid||s.st_gid)return false;
        ExecPlan q{widget,{widget},baseEnv(),{}};
        q.env.insert(q.env.end(),{"WAYLAND_DISPLAY=wayland-banana-qt","QT_QPA_PLATFORM=wayland",
                                  "QT_DEBUG_PLUGINS=1","WAYLAND_DEBUG=1"});
        app.pid=spawnPrepared(q,nullFd,logFd);
        return app.pid>0;
    }
    bool sendInput(uint8_t k,uint32_t a,uint32_t b) {
        Control c;return wire.input(k,a,b,c)&&bq_send(input,c.data(),c.size());
    }
    bool sendCapture() {
        Control c;return wire.capture(c)&&bq_send(frame,c.data(),c.size());
    }
    Received recv() {
        Frame f;const bq_peer cred{peer.pid,getuid(),getgid()};
        const int rc=bq_receive(frame,f.data(),f.size(),&cred);
        return rc==1?wire.receive(f):Received::invalid;
    }
    bool allReaped() {
        bool a=server.pid<=0||server.pollExit(),b=peer.pid<=0||peer.pollExit(),c=app.pid<=0||app.pollExit();
        return a&&b&&c;
    }
    void signalChildren(int sig) {
        server.terminate(sig);peer.terminate(sig);app.terminate(sig);
    }
    bool waitReap(double deadline) {
        while(!allReaped()&&ms()<deadline){poll(nullptr,0,20);}
        return allReaped();
    }
    bool finish(bool voluntary,bool first,const std::function<void(const std::string&)>& trace) {
        // Deliberate cancel closes the fixed Widget itself. It is not a
        // forwarded system key. A disconnect/failed child is never success.
        if(voluntary&&first&&app.alive()&&wire.ready()) {
            if(sendInput(BQ_KEY,BQ_KEY_CANCEL,1)&&sendInput(BQ_KEY,BQ_KEY_CANCEL,0)) {
                double until=ms()+250;while(app.alive()&&ms()<until)poll(nullptr,0,10);
            }
        }
        bool orderly=false;
        if(server.pid>0&&peer.pid>0) {
            Control a,b;
            // Input-module revoke before peer disconnect, in the same turn.
            bool planned=wire.stop(a,b);
            bool sentInput=planned&&bq_send(input,a.data(),a.size());
            bool sentPeer=planned&&bq_send(frame,b.data(),b.size());
            if(sentInput&&sentPeer) {
                const double until=ms()+2400;
                while(ms()<until&&!wire.stopped()) {
                    pollfd p{frame.n,POLLIN,0};int r=poll(&p,1,50);
                    if(r<0&&errno==EINTR)continue;
                    if(r<0||p.revents&(POLLERR|POLLNVAL))break;
                    if(p.revents&POLLIN) {
                        auto got=recv();
                        if(got!=Received::discarded&&got!=Received::stopped)break;
                    } else if(p.revents&POLLHUP)break;
                }
                orderly=wire.stopped()&&waitReap(ms()+800)&&server.success()&&peer.success()&&app.success();
            }
        }
        if(!allReaped()) {
            signalChildren(SIGTERM);
            if(!waitReap(ms()+300)) {
                signalChildren(SIGKILL);
                if(!waitReap(ms()+1000)) {
                    trace("Qt diagnostic: exact child still unreaped after SIGKILL; UI restart required");
                    return false;
                }
            }
        }
        return orderly;
    }
    ~Session() {
        if(!allReaped())signalChildren(SIGKILL);
        // Log remains in /run for owner readback until reboot; only this
        // ordinary unique directory can be removed, after exact child reap.
        struct stat s{};
        if(created&&allReaped()&&!lstat(runtime.c_str(),&s)&&S_ISDIR(s.st_mode)&&
           s.st_dev==runtimeId.st_dev&&s.st_ino==runtimeId.st_ino&&!s.st_uid&&
           (s.st_mode&07777)==0700) {
            std::error_code e;std::filesystem::remove_all(runtime,e);
        }
    }
};
} // namespace
bool available() {
    struct stat s{};
    if(geteuid()!=0||getegid()!=0||lstat("/etc/banana/update-enabled",&s)==0||errno!=ENOENT)return false;
    using duo_easyrpg::ownerTestMarker;
    return ownerTestMarker("/etc/banana/board","duolite\n")&&
           ownerTestMarker("/etc/banana/update-family","duolite-rgds-v1\n")&&
           duo_easyrpg::ownerTest()&&ownedFile(marker,false,generationMarker)&&
           ownedFile(weston,true)&&ownedFile(module,false)&&ownedFile(kiosk,false)&&ownedFile(backend,false)&&
           ownedFile(capturePeer,true)&&ownedFile(widget,true);
}
Result run(Display& display,Input& input,int signalFd,const std::function<void(const std::string&)>& trace) {
    Result result;
    if(!available()||!display.qtDiagnosticActive()||display.width(0)!=1707||display.height()!=960||
       !display.duoLiteGeometry())return result;
    Session s;
    const auto log=[&](const std::string& m){if(trace)trace(m);};
    if(!s.make(display.width(0),display.height())) {
        log("Qt diagnostic: private process/FD startup refused");
        (void)s.finish(false,false,log);
        result.supervised=s.allReaped();return result;
    }
    result.started=true;result.logPath=s.logPath;
    std::vector<uint32_t> pixels(s.wire.geometry().bytes/4u);
    std::array<bool,9> pressed{};int finger=-1;bool button=false;
    bool quit=false,failed=false,selectedPress=false;
    const double startup=ms()+8000,deadline=ms()+120000;
    double nextCapture=ms(),frameDeadline=0,displayDeadline=0,lastBoot=ms(CLOCK_BOOTTIME);
    uint64_t pendingDisplay=0;
    Sample previous=Sample::invalid;
    // Drain entry action/touch release queues; never forward launcher input.
    int devices[32];int count=input.fds(devices,32);
    for(int i=0;i<count;i++)input.read(devices[i],[](const InputEvent&){});
    auto send=[&](uint8_t k,uint32_t a,uint32_t b){if(!s.sendInput(k,a,b))failed=true;};
    while(!quit&&!failed) {
        double now=ms(),boot=ms(CLOCK_BOOTTIME);
        if(now<0||boot<0||boot-lastBoot>1500||now>deadline||(!result.firstFrame&&now>startup)||
           (frameDeadline&&now>frameDeadline)||(displayDeadline&&now>displayDeadline)) {failed=true;break;}
        lastBoot=boot;
        if(s.server.pollExit()||s.peer.pollExit()||(s.app.pid>0&&s.app.pollExit())){failed=true;break;}
        if(s.wire.ready()&&s.app.pid>0&&!s.wire.waiting()&&now>=nextCapture) {
            if(!s.sendCapture()){failed=true;break;}
            frameDeadline=now+1800;
        }
        std::array<pollfd,35> p{};count=input.fds(devices,32);
        p[0]={s.frame.n,POLLIN,0};p[1]={display.pollFd(),POLLIN,0};p[2]={signalFd,POLLIN,0};
        for(int i=0;i<count;i++)p[3+i]={devices[i],POLLIN,0};
        int rc=poll(p.data(),3+count,30);
        if(rc<0&&errno==EINTR)continue;
        if(rc<0||p[2].revents){quit=true;break;} // leave signals for existing UI lifecycle
        if(p[0].revents&POLLIN) {
            auto got=s.recv();
            if(got==Received::session) {
                if(!s.launchWidget())failed=true;
                nextCapture=ms();
            } else if(got==Received::pixels) {
                frameDeadline=0;
                if(!readFrame(s.mem,s.wire.geometry(),pixels)){failed=true;break;}
                const auto color=sample(pixels,s.wire.geometry());const auto id=s.wire.frameId();
                if(color==Sample::invalid) {
                    if(result.firstFrame||!s.wire.discardStartup()){failed=true;break;}
                    nextCapture=ms()+100;
                } else if(!result.firstFrame&&color!=Sample::initial) {failed=true;break;}
                else {
                    if(!display.presentQtDiagnostic(pixels.data(),id)||!s.wire.submitted(id)){failed=true;break;}
                    pendingDisplay=id;displayDeadline=ms()+300;
                    if(selectedPress&&previous!=Sample::invalid&&color!=previous&&!result.inputObserved) {
                        // Evidence is finalized only after the exact displaying flip.
                        result.inputSamplePending=true;
                    }
                    previous=color;
                }
            } else {failed=true;break;}
        }
        if(p[0].revents&(POLLERR|POLLHUP|POLLNVAL)){failed=true;break;}
        if(p[1].revents&POLLIN) {
            display.handleEvents();
            const auto ack=display.takeQtDiagnosticAck();
            if(ack) {
                if(ack!=pendingDisplay||!s.wire.completed(ack)){failed=true;break;}
                pendingDisplay=0;displayDeadline=0;nextCapture=ms()+100;
                if(!result.firstFrame) {result.firstFrame=true;log("Qt diagnostic: real compositor bands and initial block reached exact top DRM flip ACK");}
                if(result.inputSamplePending&&!result.inputObserved) {
                    result.inputObserved=true;result.inputSamplePending=false;
                    log("Qt diagnostic: selected input changed compositor center block and reached exact top DRM flip ACK");
                }
            }
        }
        if(p[1].revents&(POLLERR|POLLHUP|POLLNVAL)){failed=true;break;}
        for(int i=0;i<count&&!failed&&!quit;i++) {
            if(p[3+i].revents&(POLLERR|POLLHUP|POLLNVAL)){failed=true;break;}
            if(!(p[3+i].revents&POLLIN))continue;
            input.read(devices[i],[&](const InputEvent& e){
                if(quit||failed)return;
                if(e.type==InputEvent::PRESS&&(e.key==Key::B||e.key==Key::START||e.key==Key::MENU)) {quit=true;result.voluntary=true;return;}
                if(!result.firstFrame)return;
                if(e.type==InputEvent::PRESS||e.type==InputEvent::RELEASE) {
                    uint32_t k=selected(e.key);if(!k)return;
                    bool down=e.type==InputEvent::PRESS;
                    if(pressed[k]==down)return;
                    pressed[k]=down;
                    send(BQ_KEY,k,down);if(down)selectedPress=true;return;
                }
                // Lower Settings touch never reaches the compositor.
                if(e.screen!=0||!e.touchPrimary)return;
                uint32_t x,y;
                if(e.type==InputEvent::TOUCH_DOWN&&!button&&!e.touchCancelled&&point(e.x,e.y,s.wire.geometry(),x,y)) {
                    finger=e.touchId;button=true;send(BQ_POINT,x,y);send(BQ_BUTTON,BQ_BUTTON_LEFT,1);selectedPress=true;
                } else if(button&&e.touchId==finger) {
                    if(e.touchCancelled||e.type==InputEvent::TOUCH_UP){send(BQ_BUTTON,BQ_BUTTON_LEFT,0);button=false;finger=-1;}
                    else if(e.type==InputEvent::TOUCH_MOVE&&point(e.x,e.y,s.wire.geometry(),x,y))send(BQ_POINT,x,y);
                }
            });
        }
        if(input.rescanDue()){failed=true;break;}
    }
    const bool orderly=s.finish(result.voluntary&&!failed,result.firstFrame,log);
    result.cleanStop=orderly&&result.voluntary&&!failed;
    result.supervised=s.allReaped();
    // An outstanding physical flip has to drain, even on peer failure.
    const double drain=ms()+300;
    while(display.flipPending()&&ms()<drain) {
        pollfd p{display.pollFd(),POLLIN,0};int rc=poll(&p,1,30);
        if(rc>0&&p.revents&POLLIN)display.handleEvents();
    }
    if(pendingDisplay) {
        const auto ack=display.takeQtDiagnosticAck();
        result.displaySafe=ack==pendingDisplay&&!display.flipPending();
    } else result.displaySafe=!display.flipPending();
    log(std::string("Qt diagnostic: stop ")+(result.cleanStop?"acknowledged and exact children reaped":"unqualified/fail-closed")+
        "; log "+result.logPath);
    return result;
}
} // namespace banana::qt_parent
