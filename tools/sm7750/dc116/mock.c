#include <assert.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <unistd.h>
#include <sys/stat.h>
int main(int argc,char**argv) {
    assert(argc==2 && !strcmp(argv[1],"/data/roms/dreamcast/한글.chd"));
    assert(getuid()==1000 && !strcmp(getenv("BANANA_GAME_KEY"),"게임"));
    struct stat ns,fd;
    assert(!stat("/proc/self/ns/net",&ns));
    assert(!fstat(atoi(getenv("BANANA_DRM_LEASE_FD")),&fd) && S_ISCHR(fd.st_mode));
    unsigned long long dev,ino;
    FILE *f=fopen("/run/banana-dc-net","r");
    assert(f && fscanf(f,"%llu:%llu",&dev,&ino)==2 && dev==ns.st_dev && ino==ns.st_ino);
    fclose(f);
    f=fopen(getenv("BANANA_EASY_STATUS_FILE"),"wx");
    assert(f); fputs("running\nFlycast\nBANANA_SA_CAPS_V1:quit\n",f);fclose(f);
    usleep(250000);
    return 17;
}
