#include <assert.h>
#include <errno.h>
#include <fcntl.h>
#include <stdio.h>
#include <stdlib.h>
#include <unistd.h>
int main(void){
    assert(setenv("BANANA_RA_FLYCAST_LEASE_ONLY","1",1)==0);
    int fd=open("/dev/null",O_RDONLY);assert(fd>=0);
    char val[32];snprintf(val,sizeof val,"%d",fd);
    assert(setenv("BANANA_DRM_LEASE_FD",val,1)==0);
    // Deliberately nonexistent DRM path and a non-DRM inherited device.
    errno=0;assert(open("/dev/dri/card-NO-SUCH-FLYCAST-DEVICE",O_RDONLY)<0&&errno==EACCES);
    errno=0;assert(open("card-NO-SUCH-FLYCAST-DEVICE",O_RDONLY)<0&&errno==EACCES);
    int other=open("/dev/null",O_RDONLY);assert(other>=0);close(other);close(fd);
    puts("PASS actual lease shim denies Flycast DRM fallback; unrelated files remain available");
}
