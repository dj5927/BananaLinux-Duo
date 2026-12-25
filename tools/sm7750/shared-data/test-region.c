#define _GNU_SOURCE
#include "data-region.h"
#include <stdio.h>
#include <sys/mman.h>
#include <assert.h>
#include <fcntl.h>

int main(int argc,char **argv)
{
    assert(argc==2);
    int src=open(argv[1],O_RDONLY|O_NOFOLLOW|O_NONBLOCK);
    unsigned char ref[REGION_SIZE],data[2*REGION_SIZE];
    assert(src>=0 && read(src,ref,sizeof(ref))==sizeof(ref));
    assert(!memcmp(ref+3,"EXFAT   ",8) && !ref[106] && !ref[107]);
    close(src);
    int a=memfd_create("whole",0),b=memfd_create("external",0);
    assert(a>=0 && b>=0);
    for(int i=0;i<2;i++) memcpy(data+i*REGION_SIZE,ref,REGION_SIZE);
    assert(pwrite(a,data,sizeof(data),DATA_BASE)==sizeof(data));
    assert(pwrite(b,data,sizeof(data),0)==sizeof(data));
    assert(data_regions(a,b,ref));
    unsigned fields[]={0,64,72,100,106,107,110,112,510,5632};
    for(int i=0;i<2;i++) {
        for(unsigned j=0;j<sizeof(fields)/sizeof(fields[0]);j++){
            unsigned index=i*REGION_SIZE+fields[j];
            unsigned char v=fields[j]==112?125:(data[index]^1);
            assert(pwrite(a,&v,1,DATA_BASE+index)==1 && !data_regions(a,b,ref));
            assert(pwrite(b,&v,1,index)==1 && !data_regions(a,b,ref));
            assert(pwrite(a,data+index,1,DATA_BASE+index)==1 && pwrite(b,data+index,1,index)==1);
        }
    }
    unsigned char percent=45;
    assert(pwrite(a,&percent,1,DATA_BASE+112)==1 && pwrite(b,&percent,1,112)==1);
    assert(data_regions(a,b,ref));
    assert(!ftruncate(b,sizeof(data)-1) && !data_regions(a,b,ref));
    puts("PASS primary, backup, offset, size, dirty, serial, checksum, utilization, short read and mirror");
}
