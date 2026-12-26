// Exercise the packed Python worker and client using an isolated disposable root.
#define _GNU_SOURCE
#include <assert.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <fcntl.h>
#include <unistd.h>
#include <sys/stat.h>
#include <sys/wait.h>
#include <sys/prctl.h>
#include <signal.h>
#include <grp.h>
#include <errno.h>
#include <sys/socket.h>
#include "offline.h"
#include "listener.h"
static void drop(void) {
    assert(!setgroups(0,NULL) && !setgid(1000) && !setuid(1000));
    assert(!prctl(PR_SET_NO_NEW_PRIVS,1,0,0,0));
}
static void invoke(const char *file,const char *game) {
    execl("/mnt/ld-linux-x86-64.so.2","ld","--library-path","/mnt","/mnt/qemu-aarch64",
          "/usr/bin/python3.14","-I","-B",file,game,(char*)NULL);
    _exit(126);
}
int main(int argc,char**argv) {
    assert(argc==3);
    int lease=open("/dev/null",O_RDONLY);
    assert(lease==3);
    assert(!chroot(argv[1]) && !chdir("/"));
    const char *model=argv[2];
    clearenv();
    setenv("PATH","/usr/bin:/bin",1);
    setenv("LC_ALL","C.UTF-8",1);
    struct stat orig,after;
    assert(!stat("/proc/self/ns/net",&orig));
    pid_t worker=fork();
    assert(worker>=0);
    if(!worker) {
        alarm(16);
        close(lease);
        assert(dc_offline() && dc_bind());
        drop();
        invoke("/usr/libexec/banana/sm7750/dc/worker.py",NULL);
    }
    pid_t client=fork();
    assert(client>=0);
    if(!client) {
        alarm(12);
        drop();
        sleep(2);
        char path[100];
        snprintf(path,sizeof path,"/run/banana/mkxp-status-%d",getpid());
        setenv("BANANA_EASY_STATUS_FILE",path,1);
        setenv("BANANA_BOARD",model,1);
        setenv("BANANA_SM7750_SA_TOP_LEASE",model,1);
        setenv("BANANA_DRM_LEASE_FD","3",1);
        setenv("BANANA_SYSTEM","dreamcast",1);
        setenv("BANANA_TOP","DSI-1",1);
        setenv("BANANA_BOTTOM","DSI-2",1);
        setenv("BANANA_TOP_ROTATION","270",1);
        setenv("BANANA_RA_CMD","/run/banana/retroarch.cmd",1);
        setenv("BANANA_FLYCAST_OWNER_TEST_SESSION","sm7750-flycast-owner-test-v1",1);
        setenv("BANANA_GAME_KEY","게임",1);
        invoke("/usr/libexec/banana/run-flycast","/data/roms/dreamcast/한글.chd");
    }
    int code;
    assert(waitpid(client,&code,0)==client);
    kill(worker,SIGTERM);
    waitpid(worker,NULL,0);
    printf("%s client exit %d\n",model,WEXITSTATUS(code));fflush(stdout);
    assert(WIFEXITED(code)&&WEXITSTATUS(code)==17);
    assert(!stat("/proc/self/ns/net",&after)&&after.st_ino==orig.st_ino);
    char path[100];
    snprintf(path,sizeof path,"/run/banana/mkxp-status-%d",client);
    assert(!stat(path,&after)&&after.st_uid==1000);
    puts("PASS target client, target worker, isolated mock guest and status");
}
