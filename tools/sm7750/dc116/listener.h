// Bind only within the private chroot, before dropping to the UI account.
// /run is root-owned tmpfs. The game account cannot replace this entry.
#include <sys/un.h>
static int dc_bind(void) {
    const struct sockaddr_un addr={.sun_family=AF_UNIX,.sun_path="/run/banana-dc.sock"};
    int fd=socket(AF_UNIX,SOCK_SEQPACKET|SOCK_CLOEXEC,0);
    if(fd<0 || bind(fd,(const struct sockaddr*)&addr,sizeof(addr)) ||
       chmod(addr.sun_path,0600) || chown(addr.sun_path,1000,1000))return 0;
    if(fd!=3) {
        if(dup2(fd,3)<0)return 0;
        close(fd);
    }
    return fcntl(3,F_SETFD,0)==0;
}
