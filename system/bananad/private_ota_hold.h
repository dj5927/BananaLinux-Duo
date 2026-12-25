/* SPDX-License-Identifier: MIT
 * Voluntary power/lid inhibition only for the actual signed owner-private
 * Lite updater holding its own live flock. Never trust a status line, a stale
 * PID, or an editable data-card flag. No sleep/power operation in this helper.
 */
#ifndef BANANA_PRIVATE_OTA_HOLD_H
#define BANANA_PRIVATE_OTA_HOLD_H
#include <dirent.h>
#include <errno.h>
#include <fcntl.h>
#include <limits.h>
#include <signal.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/file.h>
#include <sys/stat.h>
#include <sys/statvfs.h>
#include <sys/types.h>
#include <unistd.h>

static inline int pot_path(char *out,size_t cap,const char *a,const char *b)
{
    int n=snprintf(out,cap,"%s%s",a,b);return n>=0 && (size_t)n<cap;
}
static inline int pot_directory(const char *p,uid_t uid,gid_t gid)
{
    struct stat s;
    return lstat(p,&s)==0 && S_ISDIR(s.st_mode) && s.st_uid==uid && s.st_gid==gid && !(s.st_mode&0022);
}
static inline int pot_absent(const char *p)
{
    struct stat s;return lstat(p,&s)!=0 && errno==ENOENT;
}
static inline ssize_t pot_read(int fd,char *out,size_t cap)
{
    size_t n=0;
    while(n<cap) {
        ssize_t r=read(fd,out+n,cap-n);
        if(r<0 && errno==EINTR)continue;
        if(r<0)return -1;
        if(r==0)return (ssize_t)n;
        n+=(size_t)r;
    }
    return -1; /* no silent truncation */
}
static inline ssize_t pot_owned_file(const char *p,char *out,size_t cap,int mode,uid_t uid,gid_t gid)
{
    struct stat s;
    int fd=open(p,O_RDONLY|O_NOFOLLOW|O_NONBLOCK|O_CLOEXEC);
    if(fd<0)return -1;
    ssize_t n=-1;
    if(fstat(fd,&s)==0 && S_ISREG(s.st_mode) && s.st_uid==uid && s.st_gid==gid &&
       (mode<0 ? !(s.st_mode&0022) : (s.st_mode&07777)==(mode_t)mode) &&
       s.st_size>0 && (off_t)cap>s.st_size) {
        n=pot_read(fd,out,cap);
        if(n!=s.st_size)n=-1;
    }
    close(fd);return n;
}
static inline int pot_exact(const char *p,const char *expected,int mode,uid_t uid,gid_t gid)
{
    char b[256];ssize_t n=pot_owned_file(p,b,sizeof b,mode,uid,gid);
    return n==(ssize_t)strlen(expected) && !memcmp(b,expected,(size_t)n);
}
static inline int pot_profile(const char *root,uid_t uid,gid_t gid)
{
    char p[PATH_MAX],d[PATH_MAX],identity[16385],key[4097];
    if(!pot_path(p,sizeof p,root,"/etc") || !pot_directory(p,uid,gid) ||
       !pot_path(d,sizeof d,root,"/etc/banana") || !pot_directory(d,uid,gid))return 0;
#define POT_PATH(name) pot_path(p,sizeof p,d,"/" name)
    if(!POT_PATH("owner-root-incomplete") || !pot_absent(p) || !POT_PATH("update-enabled") || !pot_absent(p) ||
       !POT_PATH("board") || !pot_exact(p,"duolite\n",-1,uid,gid) ||
       !POT_PATH("update-family") || !pot_exact(p,"duolite-rgds-v1\n",-1,uid,gid) ||
       !POT_PATH("owner-local-test-only") || !pot_exact(p,"duolite-owner-local-sd-test-not-ota-v1.0\n",0644,uid,gid) ||
       !POT_PATH("private-ota-enabled") || !pot_exact(p,"duolite-private-local-ota-test-v1\n",0444,uid,gid))return 0;
    if(!POT_PATH("private-ota-identity.json"))return 0;
    ssize_t i=pot_owned_file(p,identity,sizeof identity,0444,uid,gid);
    if(i<=2 || identity[0]!='{' || identity[i-1]!='\n' || !POT_PATH("private-ota-public.pem"))return 0;
    ssize_t k=pot_owned_file(p,key,sizeof key,0444,uid,gid);
    const char begin[]="-----BEGIN PUBLIC KEY-----\n",end[]="-----END PUBLIC KEY-----\n";
    if(k<=(ssize_t)(sizeof begin+sizeof end-2) || memcmp(key,begin,sizeof begin-1) ||
        memcmp(key+k-(sizeof end-1),end,sizeof end-1))return 0;
#undef POT_PATH
    return 1;
}
static inline pid_t pot_pid(const char *s)
{
    if(!s || !*s)return 0;
    unsigned long p=0;
    for(;*s && *s!='\n';++s) {
        if(*s<'0'||*s>'9'||p>(unsigned long)INT_MAX/10)return 0;
        p=p*10+(unsigned)(*s-'0');if(p>(unsigned long)INT_MAX)return 0;
    }
    if(*s=='\n')++s;
    return !*s && p>1?(pid_t)p:0;
}
static inline pid_t pot_awake(const char *run,uid_t uid,gid_t gid)
{
    char p[PATH_MAX],b[64];
    if(!pot_path(p,sizeof p,run,"/awake.pid"))return 0;
    ssize_t n=pot_owned_file(p,b,sizeof b,-1,uid,gid);
    if(n<=0)return 0;
    b[n]='\0';return pot_pid(b);
}
static inline int pot_writer(const char *proc,pid_t pid,const struct stat *lock,uid_t uid)
{
    if(pid<=1 || kill(pid,0)!=0)return 0;
    char d[PATH_MAX],p[PATH_MAX],cmd[1024];struct stat s;
    int n=snprintf(d,sizeof d,"%s/%ld",proc,(long)pid);
    if(n<0 || (size_t)n>=sizeof d || lstat(d,&s)!=0 || !S_ISDIR(s.st_mode) || s.st_uid!=uid)return 0;
    if(!pot_path(p,sizeof p,d,"/fd/7") || stat(p,&s)!=0 || s.st_ino!=lock->st_ino || s.st_dev!=lock->st_dev)return 0;
    if(!pot_path(p,sizeof p,d,"/cmdline"))return 0;
    int fd=open(p,O_RDONLY|O_NOFOLLOW|O_NONBLOCK|O_CLOEXEC);
    if(fd<0)return 0;
    ssize_t bytes=pot_read(fd,cmd,sizeof cmd);close(fd);
    if(bytes<=0 || cmd[bytes-1]!='\0')return 0;
    /* Kernel shebang argv is normally /bin/sh, dedicated script, action,
       package. Accept the direct script argv variant too, only at argv0/1. */
    char *tok[6];int count=0;
    for(ssize_t i=0;i<bytes && count<6;) {
        tok[count++]=cmd+i;
        char *end=memchr(cmd+i,'\0',(size_t)(bytes-i));
        if(!end)return 0;
        i=(ssize_t)(end-cmd)+1;
    }
    int at=-1;
    for(int i=0;i<count && i<2;i++)if(!strcmp(tok[i],"/usr/libexec/banana/update-duolite-rgds"))at=i;
    if(at<0 || count!=at+3 || strcmp(tok[at+1],"apply-private-local-signed"))return 0;
    const char prefix[]="/data/banana/updates/banana-duolite-rgds-",suffix[]=".update.tar";
    const char *a=tok[at+2];size_t size=strlen(a);
    if(size<=sizeof prefix+sizeof suffix-2 || size>sizeof prefix+sizeof suffix+64-2 ||
       strncmp(a,prefix,sizeof prefix-1) || strcmp(a+size-(sizeof suffix-1),suffix))return 0;
    for(size_t i=sizeof prefix-1;i<size-(sizeof suffix-1);i++) {
        char c=a[i];
        if(!((c>='0'&&c<='9')||(c>='a'&&c<='z')||(c>='A'&&c<='Z')||c=='.'||c=='+'||c=='-'))return 0;
    }
    return 1;
}
static inline int pot_busy(int fd)
{
    int result;
    do {result=flock(fd,LOCK_EX|LOCK_NB);} while(result<0 && errno==EINTR);
    if(result==0) { flock(fd,LOCK_UN);return 0; }
    return errno==EWOULDBLOCK || errno==EAGAIN;
}
/* Separate root/run/proc arguments are only for regular-file fixture tests.
   The daemon wrapper below uses fixed actual immutable/runtime/proc paths. */
static inline int private_ota_hold_at(const char *root,const char *run,const char *proc,uid_t uid,gid_t gid)
{
    if(!pot_profile(root,uid,gid) || !pot_directory(run,uid,gid))return 0;
    char p[PATH_MAX];struct stat lock;
    if(!pot_path(p,sizeof p,run,"/update-apply.lock"))return 0;
    int fd=open(p,O_RDONLY|O_NOFOLLOW|O_NONBLOCK|O_CLOEXEC);
    if(fd<0)return 0;
    int held=0;
    if(fstat(fd,&lock)==0 && S_ISREG(lock.st_mode) && lock.st_uid==uid && lock.st_gid==gid &&
       !(lock.st_mode&0022) && pot_busy(fd)) {
        pid_t pid=pot_awake(run,uid,gid);
        held=pot_writer(proc,pid,&lock,uid);
        /* An unrelated background job may have replaced awake.pid. Confirm
           the actual held writer by exact process/FD rather than trusting
           any stale status/PID alone. Only scans when the flock is active. */
        if(!held) {
            DIR *dir=opendir(proc);
            if(dir) {
                struct dirent *entry;
                for(unsigned limit=0;!held && limit<4096 && (entry=readdir(dir));limit++) {
                    pid_t candidate=pot_pid(entry->d_name);
                    if(candidate>1 && candidate!=pid)held=pot_writer(proc,candidate,&lock,uid);
                }
                closedir(dir);
            }
        }
        if(held)held=pot_busy(fd); /* the matching writer may have exited */
    }
    close(fd);return held;
}
static inline int private_ota_hold_active(void)
{
    struct statvfs fs;
    return statvfs("/",&fs)==0 && (fs.f_flag&ST_RDONLY) &&
        pot_directory("/run",0,0) && private_ota_hold_at("","/run/banana","/proc",0,0);
}
static inline int private_ota_voluntary_power_reason(const char *why)
{
    return why && !strcmp(why,"power held");
}
/* Preserve the daemon's ordinary lid_held/reset behavior. Avoid re-writing
   backlight sysfs on every poll while a closed lid is deliberately awake. */
static inline int private_ota_lid_hold_once(int *held)
{
    if(*held)return 0;
    *held=1;return 1;
}
#endif
