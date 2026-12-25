#define _GNU_SOURCE
#include "slot-view.h"
#include <assert.h>
#include <stdio.h>
#include <sys/mman.h>

int main(void)
{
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
