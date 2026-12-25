/* Only accepts a private test directory on tmpfs. No device operations. */
#define _GNU_SOURCE
#include "trial.h"
#include <fcntl.h>
#include <errno.h>
#include <sys/file.h>
#include <sys/vfs.h>
#include <sys/stat.h>
#include <unistd.h>
#include <stdlib.h>
#include <linux/magic.h>

#define RECORD "banana-boot-trial"
#define CHECK(x) do { if (!(x)) return 70; } while (0)
static int save(int dir,const char *path,const char *data,size_t len,int interrupt)
{
    char stage[]=".stage.XXXXXX";
    int fd=mkstemp(stage);
    if (fd<0) return 0;
    int ok=write(fd,data,len)==(ssize_t)len && !fsync(fd);
    if (close(fd) || !ok || interrupt) return 0;
    return !rename(stage,path) && !fsync(dir);
}
int main(int argc,char **argv)
{
    CHECK(argc==12);
    int dir=open(".",O_RDONLY|O_DIRECTORY);
    CHECK(dir>=0);
    struct statfs fs;
    struct stat st;
    CHECK(!fstatfs(dir,&fs) && fs.f_type==TMPFS_MAGIC && !fstat(dir,&st) &&
          st.st_uid==getuid() && (st.st_mode&0777)==0700);
    int lock=open("sm7750-test.lock",O_RDWR|O_NOFOLLOW|O_NONBLOCK);
    CHECK(lock>=0 && !fstat(lock,&st) && S_ISREG(st.st_mode) && st.st_nlink==1 &&
          st.st_uid==getuid() && !flock(lock,LOCK_EX));
    CHECK(strlen(argv[1])==2);
    struct trial_identity id={argv[1][0],argv[1][1],argv[2],argv[3]};
    CHECK(fstatat(dir,"next.fixture",&st,AT_SYMLINK_NOFOLLOW)<0 && errno==ENOENT);
    char raw[160];
    int fd=open(RECORD,O_RDONLY|O_NOFOLLOW|O_NONBLOCK);
    CHECK(fd>=0 && !fstat(fd,&st) && S_ISREG(st.st_mode) && st.st_nlink==1 &&
          st.st_uid==getuid() && st.st_size>0 && st.st_size<160);
    ssize_t n=read(fd,raw,sizeof(raw));
    CHECK(n==st.st_size && !close(fd));
    int count=trial_parse(&id,raw,(size_t)n);
    CHECK(count>=0);
    int starting=!strcmp(argv[4],"start");
    CHECK(starting || !strcmp(argv[4],"poll"));
    CHECK(strlen(argv[5])==1 && strspn(argv[5],"01")==1);
    for(int j=7;j<9;j++) CHECK(*argv[j] && strlen(argv[j])<=10 && strspn(argv[j],"0123456789")==strlen(argv[j]));
    CHECK(!strcmp(argv[10],"interrupt") || !strcmp(argv[10],"ok"));
    int before=starting?count:atoi(argv[5]);
    CHECK(starting || (before>=0 && before<2 && count==before+1));
    const char *bits=argv[6];
    CHECK(strlen(bits)==5 && strspn(bits,"01")==5);
    struct trial_observation o={bits[0]=='1',bits[1]=='1',bits[2]=='1',
        bits[3]=='1',bits[4]=='1',strtoull(argv[7],NULL,10),strtoull(argv[8],NULL,10)};
    CHECK(strlen(argv[9])==1 && argv[9][0]==id.candidate);
    enum trial_action a=trial_decide(before,starting,&o);
    /* Test stand-in for the per-boot /run latch. Use a fixture boot
     * number instead of deleting a shared marker during restart tests. */
    CHECK(strlen(argv[11])==1 && strspn(argv[11],"0123456789")==1);
    char latch[]="started.0";
    latch[8]=argv[11][0];
    if (starting && a!=HOLD) {
        int once=open(latch,O_WRONLY|O_CREAT|O_EXCL|O_NOFOLLOW,0600);
        CHECK(once>=0);
        CHECK(write(once,raw,(size_t)n)==n && !close(once));
    } else if (!starting) {
        int once=open(latch,O_RDONLY|O_NOFOLLOW|O_NONBLOCK);
        char snapshot[160];
        CHECK(once>=0 && !fstat(once,&st) && S_ISREG(st.st_mode) &&
              st.st_nlink==1 && st.st_uid==getuid());
        ssize_t bytes=read(once,snapshot,sizeof(snapshot));
        CHECK(bytes>0 && !close(once) && trial_parse(&id,snapshot,(size_t)bytes)==before);
    }
    int interrupt=!strcmp(argv[10],"interrupt");
    if (a==COUNT_START) {
        int len=trial_format(&id,before+1,raw);
        CHECK(len && save(dir,RECORD,raw,(size_t)len,interrupt));
        printf("start %d\n",before);
    } else if (a==CONFIRM) {
        CHECK(!unlink(RECORD) && !fsync(dir));
        puts("confirmed");
    } else if (a==RESTORE_NEXT || a==RESTORE_REBOOT) {
        CHECK(save(dir,"next.fixture",&id.previous,1,interrupt));
        CHECK(!unlink(RECORD) && !fsync(dir));
        puts(a==RESTORE_REBOOT?"restore-reboot":"restore-next");
    } else puts(a==WAIT_FOR_MENU?"wait":"hold");
    return 0;
}
