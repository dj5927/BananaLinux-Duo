#define _GNU_SOURCE
#include "mount-view.h"
#include <assert.h>
#include <sched.h>
#include <stdlib.h>

struct fixture { dev_t dev; int calls, fail; };
static int same(int fd,void *opaque)
{
    struct fixture *f = opaque;
    struct stat st;
    return !fstat(fd,&st) && st.st_rdev == f->dev && ++f->calls != f->fail;
}

int main(int argc,char **argv)
{
    assert(argc==6);
    assert(!unshare(CLONE_NEWNS));
    assert(!mount(NULL,"/",NULL,MS_REC|MS_PRIVATE,NULL));
    char root[]="/tmp/sm7750-test-XXXXXX";
    assert(mkdtemp(root));
    int file=open(argv[1],O_RDONLY|O_CLOEXEC|O_NOFOLLOW|O_NONBLOCK);
    struct stat st,base;
    assert(file>=0 && !fstat(file,&st) && S_ISREG(st.st_mode) &&
           st.st_size==2*REGION_BYTES && !(st.st_mode&0222));
    struct loop_config cfg={.fd=(unsigned)file,.info={.lo_flags=VIEW_FLAGS}};
    int disk=attach_auto(&cfg);
    if (disk<0) {perror("fixture loop");return 1;}
    assert(!fstat(disk,&st) && !stat(root,&base));
    struct fixture f={.dev=st.st_rdev};
    /* A confirmed fallback must use its own independent pin. */
    const int order[]={0,1,0};
    for (int step=0;step<3;step++) {
        int i=order[step];
        struct slot_pin pin={.slot=(char)('A'+i),.bytes=strtoull(argv[2+2*i],NULL,10)};
        const char *hex=argv[3+2*i];
        assert(strlen(hex)==64 && strspn(hex,"0123456789abcdef")==64);
        for(int k=0;k<32;k++) assert(sscanf(hex+k*2,"%2hhx",&pin.digest[k])==1);
        for(int fail=0;fail<=(step==2?0:5);fail++){
            f.calls=0; f.fail=fail;
            if(fail==4 || fail==5) pin.digest[0]^=1;
            const char *why=mount_slot(disk,&pin,fail==5?"/proc/self/fd/-1":root,same,&f);
            printf("%c case %d %s\n",pin.slot,fail,why?why:"mounted");
            fflush(stdout);
            if(!fail){
                assert(!why);
                char name[256],buf[128]={0};
                snprintf(name,sizeof(name),"%s/etc/banana/sm7750-shared-core-prototype-scope",root);
                int scope=open(name,O_RDONLY|O_NOFOLLOW|O_CLOEXEC);
                assert(scope>=0 && read(scope,buf,sizeof(buf)-1)>0 && strstr(buf,"physical_tested=false"));
                close(scope);
                assert(!umount2(root,UMOUNT_NOFOLLOW));
            }else{
                const char *errors[]={"","backing","media","post-mount","digest","mount"};
                assert(why && !strcmp(why,errors[fail]));
            }
            assert(!stat(root,&st) && st.st_dev==base.st_dev);
        }
    }
    close(disk);close(file);assert(!rmdir(root));
    puts("PASS private loop-backed fixture, slots, flags, media change, digest, cleanup");
}
