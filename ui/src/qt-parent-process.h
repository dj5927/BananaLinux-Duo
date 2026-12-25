// SPDX-License-Identifier: MIT
#pragma once
#include <cerrno>
#include <csignal>
#include <fcntl.h>
#include <sys/prctl.h>
#include <sys/resource.h>
#include <sys/syscall.h>
#include <sys/types.h>
#include <sys/wait.h>
#include <unistd.h>
#include <vector>
#include <string>
namespace banana::qt_parent {
// Only the parent constructs fixed path/argv/env lists. Nothing is parsed or
// allocated in the multithreaded UI's child between fork and fixed execve.
struct ExecPlan {
    std::string path;
    std::vector<std::string> args,env;
    std::vector<int> inherit;
};
inline pid_t spawnPrepared(ExecPlan& p,int nullFd,int logFd) {
    if(p.path.empty()||p.path.front()!='/'||nullFd<3||logFd<3||p.args.empty())return -1;
    for(size_t i=0;i<p.inherit.size();++i) {
        int f=p.inherit[i];if(f<3||f==nullFd||f==logFd||fcntl(f,F_GETFD)<0)return -1;
        for(size_t j=0;j<i;++j)if(p.inherit[j]==f)return -1;
    }
    std::vector<char*> argv,envp;
    for(auto& s:p.args)argv.push_back(s.data());
    argv.push_back(nullptr);
    for(auto& s:p.env)envp.push_back(s.data());
    envp.push_back(nullptr);
    const pid_t parent=getpid(),pid=fork();
    if(pid!=0)return pid;
    if(prctl(PR_SET_PDEATHSIG,SIGKILL)||getppid()!=parent||setsid()<0)_exit(126);
    if(dup2(nullFd,0)<0||dup2(logFd,1)<0||dup2(logFd,2)<0)_exit(126);
    // Kernel close_range CLOEXEC, no fallback that silently leaks a KMS/input
    // descriptor. Explicit allowlist is cleared only after closing all others
    // at exec. Use Linux ABI flag (1U<<2) on older libc headers.
#ifdef SYS_close_range
    if(syscall(SYS_close_range,3u,~0u,1u<<2)<0)_exit(126);
#else
    _exit(126);
#endif
    for(int f:p.inherit)if(fcntl(f,F_SETFD,0)<0)_exit(126);
    struct sigaction action{};action.sa_handler=SIG_DFL;sigemptyset(&action.sa_mask);
    for(int signal:{SIGPIPE,SIGTERM,SIGINT,SIGUSR1,SIGUSR2})
        if(sigaction(signal,&action,nullptr))_exit(126);
    sigset_t empty;sigemptyset(&empty);if(sigprocmask(SIG_SETMASK,&empty,nullptr))_exit(126);
    const struct rlimit logLimit{8u*1024u*1024u,8u*1024u*1024u};
    if(setrlimit(RLIMIT_FSIZE,&logLimit))_exit(126);
    execve(p.path.c_str(),argv.data(),envp.data());_exit(126);
}
struct Child {
    pid_t pid=-1;int status=0;bool reaped=false,valid=true;
    void signalExact(int sig) {
        if(pid<=0||reaped)return;
        // A direct unreaped child PID cannot have been reused. The child
        // created its own session, so no unrelated session can join its PGID.
        // Before exec/setsid failure only the exact direct PID is signalled.
        if(getpgid(pid)==pid&&getsid(pid)==pid)(void)kill(-pid,sig);
        else (void)kill(pid,sig);
    }
    bool pollExit() {
        if(pid<=0||reaped)return reaped;
        siginfo_t info{};int rc;
        do{rc=waitid(P_PID,static_cast<id_t>(pid),&info,WEXITED|WNOHANG|WNOWAIT);}while(rc<0&&errno==EINTR);
        if(rc<0){reaped=true;valid=false;return true;}
        if(info.si_pid==0)return false;
        if(info.si_pid!=pid){reaped=true;valid=false;return true;}
        // Observe exit without reap, clean any unexpected in-group helper
        // while the exact session leader PID is still reserved, then reap.
        signalExact(SIGKILL);
        pid_t r;do{r=waitpid(pid,&status,0);}while(r<0&&errno==EINTR);
        reaped=true;valid=r==pid;return true;
    }
    bool alive() {return pid>0&&!pollExit();}
    bool success() const {return pid>0&&reaped&&valid&&WIFEXITED(status)&&WEXITSTATUS(status)==0;}
    void terminate(int sig) {if(alive())signalExact(sig);}
};
} // namespace banana::qt_parent
