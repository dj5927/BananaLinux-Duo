#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Actual parent helper + exact launcher predicate across fork/exec; no DRM/game."""
import ast
import os
from pathlib import Path
import subprocess
import sys
import tempfile

def launcher_predicate(launcher):
    # Evaluate the actual unchanged delivered wrapper's gate expression,
    # not a handwritten mirror that could miss future contract drift.
    tree=ast.parse(Path(launcher).read_text())
    matches=[n for n in ast.walk(tree) if isinstance(n,ast.Call) and
             isinstance(n.func,ast.Name) and n.func.id=="require" and len(n.args)==2 and
             isinstance(n.args[1],ast.Constant) and n.args[1].value=="Missing parent lower session"]
    assert len(matches)==1
    return compile(ast.Expression(matches[0].args[0]),str(launcher),"eval")

if len(sys.argv)>1 and sys.argv[1]=="--verify":
    launcher,pid,expected,fixture_fifo,old_fd=sys.argv[2:]
    assert os.getpid()==int(pid),"exec lost the parent child PID"
    assert bool(eval(launcher_predicate(launcher),{"os":os}))==(expected=="yes")
    if expected=="yes":
        # The real test FIFO must remain parent-owned; the inherited end
        # is CLOEXEC and the wrapper reopens only the named command pipe.
        try:
            old=os.readlink(f"/proc/self/fd/{old_fd}")
            assert old!=fixture_fifo,"inherited command FD leaked into exec"
        except FileNotFoundError:pass
        fd=os.open(fixture_fifo,os.O_RDWR|os.O_NONBLOCK|os.O_NOFOLLOW|os.O_CLOEXEC)
        try:assert os.read(fd,64)==b"QUIT\n"
        finally:os.close(fd)
    sys.exit(0)

repo=Path(__file__).resolve().parents[2]
launcher=repo/"buildroot/board/duolite/owner-test/run-duckstation-lite-test"
main=(repo/"ui/src/main.cpp").read_text()
assert "const bool ownerExitOnly=liteOwnerGpu || liteDuckTest;" in main
assert "if (!ownerExitOnly && ((nativeRpg && panel) || nativePort || nativeEasy))" in main
assert "if(ownerExitOnly)return;" in main
assert "if(ownerExitOnly && a!=Settings::G_QUIT)return true;" in main
assert "if (nativeEasy && !liteDuckTest)" in main
exec_branch=main[main.index("// An exit-only child still needs"):main.index("if(liteEasyRpg) execl",main.index("// An exit-only child still needs"))]
assert "disp.verifiedDuoTopLeaseProfile()" in exec_branch
assert exec_branch.index("publishChildLowerSession(leaseFd,cmdFd)")<exec_branch.index('execl("/usr/libexec/banana/run-duckstation-lite-test"')
assert "_exit(126)" in exec_branch
launcher_predicate(launcher)
CPP=r"""
#include "duo-duck-owner-test.h"
#include <cassert>
#include <cstdio>
#include <cstdlib>
#include <fcntl.h>
#include <sys/wait.h>
#include <unistd.h>
using namespace banana::duo_duck_test;
static bool absent(const std::string& p){struct stat st{};return lstat(p.c_str(),&st)<0&&errno==ENOENT;}
static void makeFile(const std::string& p){int f=open(p.c_str(),O_WRONLY|O_CREAT|O_EXCL|O_CLOEXEC,0600);assert(f>=0);assert(write(f,"x",1)==1);close(f);}
int main(int argc,char** argv){
    assert(argc==5);
    const std::string dir=argv[1],fifo=dir+"/retroarch.cmd";
    const uid_t owner=getuid();
    assert(mkfifo(fifo.c_str(),0600)==0);
    int cmd=open(fifo.c_str(),O_RDWR|O_NONBLOCK|O_CLOEXEC);assert(cmd>=3);
    int other=open("/dev/null",O_RDONLY);assert(other>=3);
    assert(!liveInheritedLease(other)&&!liveInheritedLease(-1));close(other);
    // Same syscall flow as the UI: the exact current child PID forms the
    // names, live FIFO identity is checked, then exec keeps that PID.
    for(int scenario=0;scenario<5;++scenario){
        pid_t child=fork();assert(child>=0);
        if(child==0){
            const auto p=lowerSessionPaths(getpid(),dir);
            setenv("BANANA_SA_PAUSE_FILE","stale",1);
            makeFile(p.pause);makeFile(p.status);
            assert(prepareLowerSessionAt(cmd,p,owner));
            assert(absent(p.pause)&&absent(p.status));
            assert(std::string(getenv("BANANA_RA_CMD"))==p.fifo);
            assert(std::string(getenv("BANANA_SA_PAUSE_FILE"))==p.pause);
            assert(std::string(getenv("BANANA_EASY_STATUS_FILE"))==p.status);
            // The same publisher with the immutable production directory
            // tests exact wrapper literals without touching host /run.
            assert(publishLowerEnvironment(lowerSessionPaths(getpid())));
            if(scenario==1)unsetenv("BANANA_SA_PAUSE_FILE"); // reproduced beta3 refusal
            if(scenario==2)setenv("BANANA_SA_PAUSE_FILE",lowerSessionPaths(getppid()).pause.c_str(),1);
            if(scenario==3)setenv("BANANA_RA_CMD","/run/banana/not-retroarch.cmd",1);
            if(scenario==4)setenv("BANANA_EASY_STATUS_FILE",lowerSessionPaths(getpid()+1).status.c_str(),1);
            const auto pid=std::to_string(getpid()),fd=std::to_string(cmd);
            execl(argv[2],argv[2],"-B",argv[3],"--verify",argv[4],pid.c_str(),scenario?"no":"yes",fifo.c_str(),fd.c_str(),(char*)nullptr);
            _exit(127);
        }
        if(scenario==0)assert(write(cmd,"QUIT\n",5)==5);
        int st=0;assert(waitpid(child,&st,0)==child&&WIFEXITED(st)&&WEXITSTATUS(st)==0);
    }
    const auto p=lowerSessionPaths(getpid(),dir);
    // Refuse wrong PID, wrong device, stale symlink, changed FIFO inode,
    // or a command FD that could leak into the exec.
    auto wrong=lowerSessionPaths(getpid()+1,dir);assert(!prepareLowerSessionAt(cmd,wrong,owner));
    int regular=open((dir+"/ordinary").c_str(),O_RDWR|O_CREAT|O_CLOEXEC,0600);assert(regular>=0);
    assert(!prepareLowerSessionAt(regular,p,owner));close(regular);
    assert(!getenv("BANANA_SA_PAUSE_FILE"));
    const std::string victim=dir+"/victim";makeFile(victim);
    assert(symlink(victim.c_str(),p.pause.c_str())==0);
    assert(!prepareLowerSessionAt(cmd,p,owner)&&!absent(victim));
    assert(unlink(p.pause.c_str())==0&&unlink(victim.c_str())==0);
    assert(fcntl(cmd,F_SETFD,0)==0);
    assert(!prepareLowerSessionAt(cmd,p,owner));
    assert(fcntl(cmd,F_SETFD,FD_CLOEXEC)==0);
    assert(unlink(fifo.c_str())==0&&mkfifo(fifo.c_str(),0600)==0);
    assert(!prepareLowerSessionAt(cmd,p,owner));
    assert(!getenv("BANANA_RA_CMD")&&!getenv("BANANA_EASY_STATUS_FILE"));
    close(cmd);unlink(fifo.c_str());unlink((dir+"/ordinary").c_str());
    puts("PASS exact Duck lower session, stale-safe FIFO, child PID across exec, actual supervisor positive and four refused predicates");
}
"""
with tempfile.TemporaryDirectory(prefix="duck-lower-fixture-") as td:
    p=Path(td)
    run=p/"run";run.mkdir(mode=0o700)
    src=p/"test.cpp";src.write_text(CPP)
    binary=p/"test"
    subprocess.run(["g++","-std=c++17","-Wall","-Wextra","-Werror","-O2","-I"+str(repo/"ui/src"),str(src),"-o",str(binary)],check=True)
    subprocess.run([str(binary),str(run),sys.executable,str(Path(__file__).resolve()),str(launcher)],check=True)
