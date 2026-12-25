/* SM7750 experimental root mapping, never installed by the image build.
 * Caller owns a pinned p3 descriptor, an empty private mount directory,
 * authenticated pins and a card generation recheck callback. */
#ifndef SM7750_MOUNT_VIEW_H
#define SM7750_MOUNT_VIEW_H
#include "slot-view.h"
#include <linux/fs.h>
#include <stdio.h>
#include <sys/ioctl.h>
#include <sys/mount.h>
#include <sys/sysmacros.h>
#include <sys/statvfs.h>

static int attach_auto(const struct loop_config *cfg)
{
    int ctl = open("/dev/loop-control", O_RDONLY|O_CLOEXEC|O_NOFOLLOW);
    if (ctl < 0) return -1;
    struct stat control;
    if (fstat(ctl,&control) || !S_ISCHR(control.st_mode) ||
        control.st_rdev != makedev(10,237)) {
        close(ctl);
        return -1;
    }
    int n = ioctl(ctl, LOOP_CTL_GET_FREE);
    close(ctl);
    if (n < 0) return -1;
    char name[64];
    snprintf(name,sizeof(name),"/dev/loop%d",n);
    int fd = open(name,O_RDONLY|O_CLOEXEC|O_NOFOLLOW);
    if (fd < 0) return -1;
    struct stat st;
    if (fstat(fd,&st) || !S_ISBLK(st.st_mode) ||
        st.st_rdev != makedev(7,(unsigned)n) || ioctl(fd,LOOP_CONFIGURE,cfg)) {
        close(fd);
        return -1;
    }
    /* Never clear an arbitrary loop. The held descriptor pins our mapping
     * until the mount takes over, or close releases it on failure. */
    return fd;
}

static int observed_view(int fd, const struct loop_config *cfg,
                         const struct stat *back, dev_t expected)
{
    struct stat st;
    struct loop_info64 info = {0};
    uint64_t bytes = 0;
    int ro = 0;
    return !fstat(fd,&st) && S_ISBLK(st.st_mode) &&
        !ioctl(fd,LOOP_GET_STATUS64,&info) &&
        !ioctl(fd,BLKGETSIZE64,&bytes) && !ioctl(fd,BLKROGET,&ro) &&
        view_matches(cfg,back,&info,bytes,ro,st.st_rdev,expected);
}

/* NULL means mounted. On any other result the caller must halt handoff.
 * A cleanup failure forbids a second attempt in the same namespace. */
static const char *mount_slot(int p3, const struct slot_pin *pin, const char *root,
                              int (*still_same)(int,void *), void *context)
{
    struct stat back, loop, mounted;
    struct statvfs fs;
    struct loop_config cfg;
    uint64_t bytes;
    if (!still_same || !still_same(p3,context) || fstat(p3,&back) ||
        !S_ISBLK(back.st_mode) || ioctl(p3,BLKGETSIZE64,&bytes) ||
        !view_plan(p3,bytes,pin,&cfg)) return "backing";
    int fd = attach_auto(&cfg);
    if (fd < 0) return "configure";
    char source[64];
    snprintf(source,sizeof(source),"/proc/self/fd/%d",fd);
    const char *error = NULL;
    if (fstat(fd,&loop) || !observed_view(fd,&cfg,&back,loop.st_rdev))
        error = "mapping";
    else if (!check_view_bytes(fd,0,pin))
        error = "digest";
    else if (!still_same(p3,context))
        error = "media";
    else if (mount(source,root,"squashfs",MS_RDONLY|MS_NODEV|MS_NOSUID,NULL))
        error = "mount";
    else if (stat(root,&mounted) || !observed_view(fd,&cfg,&back,mounted.st_dev) ||
             statvfs(root,&fs) ||
             (fs.f_flag & (ST_RDONLY|ST_NODEV|ST_NOSUID)) != (ST_RDONLY|ST_NODEV|ST_NOSUID) ||
             !still_same(p3,context))
        error = umount2(root,UMOUNT_NOFOLLOW) ? "cleanup" : "post-mount";
    close(fd);
    return error;
}
#endif
