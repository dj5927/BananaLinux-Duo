// Offline only. Read full slot payloads from files. No block devices or mounts.
#define _GNU_SOURCE
#include <assert.h>
#include <stdio.h>
#include "slot-view.h"
#include "lab-pins.h"
#define SM7750_MOUNT_VIEW_H
static int valid[2], calls;
static const char *mount_slot(int fd,const struct slot_pin *pin,const char *root,
                              int (*same)(int,void *),void *ctx) {
    (void)fd;(void)root;(void)same;(void)ctx;
    ++calls;
    return valid[pin->slot-'A'] ? NULL : "digest";
}
#include "fallback.h"
#include <stdlib.h>
#include "trial.h"
static int sha256_from_fd(int fd,uint64_t size,char out[65]) { abort(); }
static int dir;
static void put(const char *name,const char *text,int flip,int adjust)
{
    unsigned char buf[256]={6};
    int n=6+2*strlen(text)+adjust;
    for(int i=0;text[i];i++)buf[4+i*2]=text[i];
    if(flip>=0)buf[flip]^=1;
    int fd=openat(dir,name,O_CREAT|O_TRUNC|O_WRONLY|O_NOFOLLOW,0600);
    assert(fd>=0 && write(fd,buf,n)==n && !close(fd));
}
static int cases;
static void verify(int expected)
{
    int counted=trial158(dir);
    assert(counted==expected);
    for(int i=0;i<16;i++){
        struct slot_choices o={&lab_pin,&backup_pin,i&1,i&2};
        valid[0]=i&4;valid[1]=i&8;calls=0;
        restrict158(counted,&o.first_ok);
        char slot='?';
        const char *error=mount_choices(-1,&o,NULL,NULL,NULL,&slot);
        int b=expected && (i&1), a=(i&2)!=0;
        char want=b&&valid[1]?'B':a&&valid[0]?'A':0;
        assert(slot==want && !!error==!want);
        assert(calls==b+(want!='B'&&a));
        ++cases;
    }
}
int main(void)
{
    assert(lab_pin.slot=='B' && backup_pin.slot=='A');
    assert(!mkdir("vars",0700));
    dir=open("vars",O_DIRECTORY|O_RDONLY);
    assert(dir>=0);
    verify(0);
    put(SELECT158,ENTRY158,-1,0);
    verify(0);
    put(PATH158,COUNT158,-1,0);
    verify(1);
    for(int j=0;j<2;j++){
        const char *key=j?SELECT158:PATH158,*value=j?ENTRY158:COUNT158;
        for(int i=0;i<6+2*(int)strlen(value);i++){
            put(key,value,i,0);
            verify(0);
        }
        for(int delta=-2;delta<=2;delta++){
            put(key,value,-1,delta);
            verify(delta==0);
        }
        assert(!linkat(dir,key,dir,"alias",0));
        verify(0);
        assert(!unlinkat(dir,key,0) && !symlinkat("alias",dir,key));
        verify(0);
        assert(!unlinkat(dir,key,0) && !unlinkat(dir,"alias",0));
        assert(!mkdirat(dir,key,0700));
        verify(0);
        assert(!unlinkat(dir,key,AT_REMOVEDIR));
        verify(0);
        put(key,value,-1,0);
        verify(1);
    }
    printf("guard158 mock BLI + slot policy: %d PASS\n",cases);
}
