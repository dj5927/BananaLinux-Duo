// SPDX-License-Identifier: MIT
// Host-only exact parent wire/state/FD/flip fixture. No device/Qt/game access.
#include "../src/qt-parent-contract.h"
#include "../src/qt-parent-process.h"
#include "../src/qt-diagnostic-flip.h"
#include <cassert>
#include <cstdio>
#include <cstdlib>
#include <array>
#include <limits>
#include <sys/mman.h>
#include <poll.h>
using namespace banana;
using namespace banana::qt_parent;
static std::array<uint8_t,16> gen{7,1,4};
static Frame packet(uint8_t kind,uint64_t seq,const bq_geometry& g) {
    Frame f;bq_frame_encode(f.data(),gen.data(),kind,seq,&g);return f;
}
static void stateTest() {
    Wire w;assert(w.init(1707,960,gen)&&w.geometry().bytes==6554880);
    Control c,in,peer;assert(!w.capture(c));
    auto ready=packet(BQ_SESSION_READY,0,w.geometry());auto wrong=ready;wrong[8]^=1;
    assert(w.receive(wrong)==Received::invalid);
    wrong=ready;wrong[6]=1;assert(w.receive(wrong)==Received::invalid);
    wrong=ready;bq_put64(wrong.data()+24,1);assert(w.receive(wrong)==Received::invalid);
    wrong=ready;bq_put32(wrong.data()+44,0);assert(w.receive(wrong)==Received::invalid);
    assert(w.receive(ready)==Received::session&&w.receive(ready)==Received::invalid);
    assert(!w.input(BQ_KEY,BQ_KEY_BACKTAB+1,1,in)&&!w.input(BQ_POINT,1707,0,in));
    assert(!w.input(BQ_BUTTON,BQ_BUTTON_LEFT,2,in)&&!w.input(BQ_CAPTURE,0,0,in));
    assert(w.input(BQ_KEY,BQ_KEY_CONFIRM,1,in)&&bq_get64(in.data()+24)==1);
    assert(w.capture(c)&&bq_get64(c.data()+24)==1&&!w.capture(c));
    auto f=packet(BQ_FRAME_READY,1,w.geometry());
    wrong=f;bq_put64(wrong.data()+24,2);assert(w.receive(wrong)==Received::invalid);
    wrong=f;bq_put64(wrong.data()+48,3);assert(w.receive(wrong)==Received::invalid);
    wrong=f;bq_put32(wrong.data()+40,6824);assert(w.receive(wrong)==Received::invalid);
    assert(w.receive(f)==Received::pixels&&w.frameId()==1);
    assert(w.receive(f)==Received::invalid&&!w.capture(c));
    assert(!w.submitted(2)&&w.submitted(1)&&!w.capture(c));
    assert(!w.completed(2)&&w.completed(1)&&!w.completed(1));
    assert(w.capture(c)&&w.receive(packet(BQ_FRAME_READY,2,w.geometry()))==Received::pixels);
    assert(w.discardStartup()&&w.capture(c)); // initial blank, never presented
    assert(w.stop(in,peer)&&bq_get64(in.data()+24)==2&&bq_get64(peer.data()+24)==4);
    assert(!w.capture(c)&&!w.input(BQ_KEY,1,1,in));
    assert(w.receive(packet(BQ_FRAME_READY,3,w.geometry()))==Received::discarded);
    assert(w.receive(packet(BQ_STOPPED,3,w.geometry()))==Received::invalid);
    assert(w.receive(packet(BQ_STOPPED,4,w.geometry()))==Received::stopped);
    assert(w.receive(packet(BQ_STOPPED,4,w.geometry()))==Received::invalid);
    Wire small;assert(!small.init(2048,2048,gen));std::array<uint8_t,16> zero{};
    assert(!small.init(1707,960,zero));
}
static void sampleTest() {
    bq_geometry g{};assert(bq_geometry_init(&g,1707,960));
    std::vector<uint32_t> p(g.bytes/4);
    for(unsigned y=0;y<g.height;y++)for(unsigned x=0;x<g.width;x++){
        p[size_t(y)*g.width+x]=y<g.height/3?0x183860:y<2*g.height/3?0xd8283c:0x23aa5a;
        if(x>=g.width/3&&x<2*g.width/3&&y>=g.height/3&&y<2*g.height/3)p[size_t(y)*g.width+x]=0x2a2a2a;
    }
    assert(sample(p,g)==Sample::initial);
    for(unsigned x:{5*g.width/12,g.width/2,7*g.width/12})p[size_t(g.height/2)*g.width+x]=0xf5dc41;
    assert(sample(p,g)==Sample::toggled);
    p[size_t(g.height/2)*g.width+g.width/2]=0;assert(sample(p,g)==Sample::toggled);
    p[size_t(g.height/6)*g.width+g.width/8]=0;assert(sample(p,g)==Sample::invalid);
    uint32_t x=0,y=0;assert(point(1706.9f,959.9f,g,x,y)&&x==1706&&y==959);
    assert(!point(1707,0,g,x,y)&&!point(-1,0,g,x,y)&&!point(std::numeric_limits<float>::quiet_NaN(),0,g,x,y));
    int m=static_cast<int>(syscall(SYS_memfd_create,"qt-test",MFD_CLOEXEC|MFD_ALLOW_SEALING));
    assert(m>=0&&!ftruncate(m,g.bytes)&&!bq_memfd_ok(m,&g));
    assert(fcntl(m,F_ADD_SEALS,F_SEAL_GROW|F_SEAL_SHRINK|F_SEAL_SEAL)==0&&bq_memfd_ok(m,&g));
    assert(ftruncate(m,g.bytes+4)<0);close(m);
}
static void flipTest() {
    QtDiagnosticFlip f;assert(f.idle());
    auto a=f.prepare(17,48);assert(a&&!f.idle()&&!f.prepare(18,48));
    assert(!f.complete(a+8,48)&&!f.complete(a,49)&&!f.complete(a,0));
    assert(f.complete(a,48)&&!f.complete(a,48)&&!f.idle()&&f.take()==17&&f.idle());
    auto b=f.prepare(18,48);assert(b&&b!=a);f.rejected(b);assert(f.idle()&&!f.complete(b,48));
    auto c=f.prepare(19,48);assert(c!=a&&c!=b);f.reset();
    auto d=f.prepare(20,48);assert(d!=c&&!f.complete(c,48)&&f.complete(d,48)&&f.take()==20);
}
static void credentialTest() {
    int f[2];assert(!socketpair(AF_UNIX,SOCK_SEQPACKET|SOCK_CLOEXEC,0,f)&&bq_passcred(f[0]));
    bq_geometry g{};assert(bq_geometry_init(&g,16,16));
    pid_t pid=fork();assert(pid>=0);
    if(!pid){
        close(f[0]);auto data=packet(BQ_SESSION_READY,0,g);
        if(!bq_send(f[1],data.data(),data.size()))_exit(1);
        _exit(0);
    }
    close(f[1]);Frame raw;pollfd dummy{}; // use bounded poll without blocking recvmsg
    dummy.fd=f[0];dummy.events=POLLIN;assert(poll(&dummy,1,1000)==1);
    bq_peer exact{pid,getuid(),getgid()};assert(bq_receive(f[0],raw.data(),raw.size(),&exact)==1);
    int status;assert(waitpid(pid,&status,0)==pid&&WIFEXITED(status)&&!WEXITSTATUS(status));close(f[0]);
    // Same channel type, valid packet bytes, but wrong actual kernel PID.
    assert(!socketpair(AF_UNIX,SOCK_SEQPACKET|SOCK_CLOEXEC,0,f)&&bq_passcred(f[0]));
    auto data=packet(BQ_SESSION_READY,0,g);assert(bq_send(f[1],data.data(),data.size()));
    assert(bq_receive(f[0],raw.data(),raw.size(),&exact)==-1);close(f[0]);close(f[1]);
    // Valid own credential but unexpected SCM_RIGHTS must be rejected and
    // the received duplicate closed, rather than becoming a device ingress.
    assert(!socketpair(AF_UNIX,SOCK_SEQPACKET|SOCK_CLOEXEC,0,f)&&bq_passcred(f[0]));
    int transfer=open("/dev/null",O_RDONLY|O_CLOEXEC);assert(transfer>=0);
    iovec io{data.data(),data.size()};
    union {cmsghdr align;unsigned char raw[CMSG_SPACE(sizeof(int))];} control{};
    msghdr msg{};msg.msg_iov=&io;msg.msg_iovlen=1;msg.msg_control=control.raw;msg.msg_controllen=sizeof control.raw;
    auto* c=CMSG_FIRSTHDR(&msg);c->cmsg_level=SOL_SOCKET;c->cmsg_type=SCM_RIGHTS;c->cmsg_len=CMSG_LEN(sizeof(int));
    memcpy(CMSG_DATA(c),&transfer,sizeof transfer);
    int next=fcntl(transfer,F_DUPFD_CLOEXEC,3);assert(next>=0);close(next);
    assert(sendmsg(f[1],&msg,MSG_NOSIGNAL)==(ssize_t)data.size());
    bq_peer self{getpid(),getuid(),getgid()};
    assert(bq_receive(f[0],raw.data(),raw.size(),&self)==-1);
    assert(fcntl(next,F_GETFD)<0&&errno==EBADF);
    close(transfer);close(f[0]);close(f[1]);
}
static int childFixture(char** a) {
    int allow=atoi(a[2]),foreign=atoi(a[3]);int pd=0;
    if(fcntl(allow,F_GETFD)<0||fcntl(foreign,F_GETFD)>=0||errno!=EBADF||
       getenv("QT_PARENT_INHERITED_TEST")||!getenv("EXPECTED")||getpgrp()!=getpid()||getsid(0)!=getpid()||
       prctl(PR_GET_PDEATHSIG,&pd)||pd!=SIGKILL)return 3;
    const char q='Q';return write(allow,&q,1)==1?0:4;
}
static void fdTest(const char* path) {
    int f[2];assert(!pipe(f));
    int foreign=fcntl(f[0],F_DUPFD,99);assert(foreign>=99);
    int n=open("/dev/null",O_RDWR|O_CLOEXEC);assert(n>=3);
    assert(!setenv("QT_PARENT_INHERITED_TEST","do-not-leak",1));
    ExecPlan plan{path,{path,"--fd-child",std::to_string(f[1]),std::to_string(foreign)},{"EXPECTED=1"},{f[1]}};
    Child c;c.pid=spawnPrepared(plan,n,n);assert(c.pid>0);close(f[1]);
    pollfd p{f[0],POLLIN,0};assert(poll(&p,1,1500)==1);char got=0;assert(read(f[0],&got,1)==1&&got=='Q');
    for(int i=0;i<100&&!c.pollExit();i++)poll(nullptr,0,10);
    assert(c.success());close(f[0]);close(foreign);close(n);
}
static int groupChild(char** a) {
    int announce=atoi(a[2]),go=atoi(a[3]);
    if(getsid(0)!=getpid()||getpgrp()!=getpid())return 9;
    pid_t helper=fork();if(helper<0)return 10;
    if(!helper){close(announce);close(go);for(;;)pause();}
    char b=0;return write(announce,&helper,sizeof helper)==sizeof helper&&read(go,&b,1)==1?0:11;
}
static void groupTest(const char* path) {
    int announce[2],go[2];assert(!pipe(announce)&&!pipe(go));
    int n=open("/dev/null",O_RDWR|O_CLOEXEC);assert(n>=3);
    ExecPlan plan{path,{path,"--group-child",std::to_string(announce[1]),std::to_string(go[0])},{},{announce[1],go[0]}};
    Child c;c.pid=spawnPrepared(plan,n,n);assert(c.pid>0);close(announce[1]);close(go[0]);
    pollfd p{announce[0],POLLIN,0};assert(poll(&p,1,1500)==1);
    pid_t child=0;assert(read(announce[0],&child,sizeof child)==sizeof child&&child>0);
    int pidfd=static_cast<int>(syscall(SYS_pidfd_open,child,0));
    if(pidfd<0){c.terminate(SIGKILL);while(!c.pollExit())poll(nullptr,0,10);assert(false);}
    assert(write(go[1],"G",1)==1);
    for(int i=0;i<100&&!c.pollExit();i++)poll(nullptr,0,10);
    assert(c.success());pollfd dead{pidfd,POLLIN,0};assert(poll(&dead,1,1500)==1&&(dead.revents&POLLIN));
    close(pidfd);close(go[1]);close(announce[0]);close(n);
}
int main(int argc,char** argv){
    if(argc==4&&std::string(argv[1])=="--fd-child")return childFixture(argv);
    if(argc==4&&std::string(argv[1])=="--group-child")return groupChild(argv);
    stateTest();sampleTest();flipTest();credentialTest();
    char self[4096];ssize_t n=readlink("/proc/self/exe",self,sizeof self-1);assert(n>0);self[n]=0;fdTest(self);groupTest(self);
    std::puts("PASS parent wire state/negative packets, actual sealed memfd, bands/input, exact CRTC/token, actual fork/credential, exec FD allowlist, exact unreaped session helper cleanup");
}
