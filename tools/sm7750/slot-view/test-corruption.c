#define _GNU_SOURCE
#include "slot-probe.h"
#include <assert.h>
#include <stdio.h>
#include <sys/mman.h>

static void test_region(char slot)
{
    int disk=memfd_create("whole",MFD_CLOEXEC);
    int part=memfd_create("p3",MFD_CLOEXEC);
    char name[64];
    snprintf(name,sizeof(name),"/proc/self/fd/%d",part);
    int ro=open(name,O_RDONLY|O_CLOEXEC);
    uint64_t base=3125248ULL*512, offset=slot=='B'?REGION_BYTES:0;
    struct slot_pin pin={.slot=slot,.bytes=131072};
    unsigned char sb[512]="hsqs";
    sb[4]=1;
    sb[13]=16;
    sb[28]=4;
    sb[42]=2;
    assert(ro>=0 && !ftruncate(part,2*REGION_BYTES) &&
           !ftruncate(disk,base+2*REGION_BYTES));
    assert(pwrite(part,sb,512,offset)==512);
    assert(pwrite(disk,sb,512,base+offset)==512);
    assert(probe_region(disk,ro,base,2*REGION_BYTES,&pin));
    assert(!probe_region(disk,ro,base,REGION_BYTES,&pin));
    pin.slot=slot=='A'?'B':'A';
    assert(!probe_region(disk,ro,base,2*REGION_BYTES,&pin));
    pin.slot=slot;
    assert(pwrite(disk,"X",1,base+offset)==1);
    assert(!probe_region(disk,ro,base,2*REGION_BYTES,&pin));
    assert(pwrite(disk,"h",1,base+offset)==1);
    pin.bytes+=4096;
    assert(!probe_region(disk,ro,base,2*REGION_BYTES,&pin));
    pin.bytes-=4096;
    assert(pwrite(part,"_BHRfS_M",8,offset+65600)==8);
    assert(!probe_region(disk,ro,base,2*REGION_BYTES,&pin));
    assert(pwrite(disk,"_BHRfS_M",8,base+offset+65600)==8);
    assert(!probe_region(disk,ro,base,2*REGION_BYTES,&pin));
    close(ro); close(part); close(disk);
}

int main(void)
{
    test_region('A');
    test_region('B');
    puts("PASS selected header, blank sibling, mirrored reads, padded size and foreign signature");
    unsigned char data[4096] = "hsqs";
    data[28] = 4;
    data[40] = 96;
    unsigned int bytes;
    struct slot_pin pin = {.slot='B', .bytes=sizeof(data)};
    assert(EVP_Digest(data,sizeof(data),pin.digest,&bytes,EVP_sha256(),NULL) && bytes==32);
    int fd = memfd_create("test-corruption", MFD_CLOEXEC);
    assert(fd>=0);
    struct loop_config config;
    assert(!view_plan(fd,REGION_BYTES*2,&pin,&config));
    assert(!view_matches(&config,&(struct stat){0},&(struct loop_info64){0},0,0,0,0));
    assert(pwrite(fd,data,sizeof(data),REGION_BYTES)==sizeof(data));
    assert(check_view_bytes(fd,REGION_BYTES,&pin));
    assert(!check_view_bytes(fd,0,&pin));
    pin.digest[31] ^= 1;
    assert(!check_view_bytes(fd,REGION_BYTES,&pin));
    pin.digest[31] ^= 1;
    assert(pwrite(fd,"x",1,REGION_BYTES+95)==1);
    assert(!check_view_bytes(fd,REGION_BYTES,&pin));
    assert(!ftruncate(fd,REGION_BYTES+4095));
    assert(!check_view_bytes(fd,REGION_BYTES,&pin));
    close(fd);
    puts("PASS writable descriptor, missing backing, wrong region, digest, byte mutation, short read");
}
