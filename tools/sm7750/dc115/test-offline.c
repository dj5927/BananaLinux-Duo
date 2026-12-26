#define _GNU_SOURCE
#include <assert.h>
#include <fcntl.h>
#include <errno.h>
#include <stdio.h>
#include <unistd.h>
#include <sys/stat.h>
#include "offline.h"
int main(int argc,char**argv) {
    assert(argc==2);
    struct stat a,b,st;
    assert(!stat("/proc/self/ns/net",&a));
    assert(!chroot(argv[1]) && !chdir("/"));
    assert(dc_offline());
    assert(!stat("/proc/self/ns/net",&b) && b.st_ino==a.st_ino);
    assert(!close(open("/etc/banana/sm7750-flycast-owner-test",O_CREAT|O_WRONLY,0644)));
    assert(!close(open("/etc/banana/update-enabled",O_CREAT|O_WRONLY,0644)));
    assert(!dc_offline());
    assert(!unlink("/etc/banana/update-enabled"));
    assert(dc_offline());
    assert(!stat("/proc/self/ns/net",&b) && b.st_ino!=a.st_ino);
    assert(!stat("/run/banana-dc-net",&st) && st.st_uid==0 && (st.st_mode&07777)==0644);
    unsigned long long dev,ino;
    FILE *f=fopen("/run/banana-dc-net","r");
    assert(f && fscanf(f,"%llu:%llu",&dev,&ino)==2 && dev==b.st_dev && ino==b.st_ino);
    puts("PASS unchanged recovery, OTA exclusion, distinct network and matching receipt");
}
