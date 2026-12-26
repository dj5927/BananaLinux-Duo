// Only the disposable offline SD session. Never use in an OTA-enabled build.
// Run in init's child after chroot, before owner_drop. PID 1 stays unchanged.
#include <sched.h>
static int dc_offline(void) {
    struct stat before, after, flag;
    if (lstat("/etc/banana/sm7750-flycast-owner-test",&flag))
        return errno==ENOENT; // unmodified recovery root
    if (!S_ISREG(flag.st_mode) || flag.st_uid || flag.st_gid ||
        (flag.st_mode&07777)!=0644 || !lstat("/etc/banana/update-enabled",&flag) ||
        errno!=ENOENT) return 0;
    if (stat("/proc/self/ns/net",&before) || unshare(CLONE_NEWNET) ||
        stat("/proc/self/ns/net",&after) ||
        (before.st_dev==after.st_dev && before.st_ino==after.st_ino)) return 0;
    char text[80];
    int n=snprintf(text,sizeof text,"%llu:%llu\n",(unsigned long long)after.st_dev,
                   (unsigned long long)after.st_ino);
    if (n<=0 || (size_t)n>=sizeof text) return 0;
    int fd=open("/run/banana-dc-net",O_WRONLY|O_CREAT|O_EXCL|O_NOFOLLOW|O_CLOEXEC,0600);
    if (fd<0) return 0;
    int ok=write(fd,text,n)==n && !fchmod(fd,0644);
    return !close(fd) && ok;
}
