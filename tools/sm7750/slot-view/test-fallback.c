#define _GNU_SOURCE
#include "fallback.h"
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
    struct slot_pin pins[2];
    for (int i=0;i<2;i++) {
        pins[i]=(struct slot_pin){.slot=(char)('A'+i),.bytes=strtoull(argv[2+2*i],NULL,10)};
        const char *hex=argv[3+2*i];
        assert(strlen(hex)==64 && strspn(hex,"0123456789abcdef")==64);
        for(int k=0;k<32;k++) assert(sscanf(hex+k*2,"%2hhx",&pins[i].digest[k])==1);
    }
    for(int i=0;i<2;i++){
        struct slot_choices policy;
        assert(!inspect_choices(file,disk,0,2*REGION_BYTES,&pins[i],&pins[i],&policy));
        for(int mode=0;mode<6;mode++){
            struct slot_pin primary=pins[i], backup=pins[1-i];
            if(mode==1 || mode==2 || mode==5) primary.digest[0]^=1;
            if(mode==2) backup.digest[0]^=1;
            assert(inspect_choices(file,disk,0,2*REGION_BYTES,&primary,&backup,&policy));
            assert(policy.first_ok && policy.second_ok);
            f.calls=0;
            f.fail=mode==3 ? 2 : mode==4 ? 3 : mode==5 ? 2 : 0;
            char chosen='X';
            const char *why=mount_choices(disk,&policy,root,same,&f,&chosen);
            printf("%c mode %d selected %c result %s calls %d\n",primary.slot,mode,
                   chosen?chosen:'-',why?why:"mounted",f.calls);
            fflush(stdout);
            if(mode<=1) {
                assert(!why && chosen==(mode?backup.slot:primary.slot));
                assert(f.calls==(mode?4:3));
                char name[256],buf[128]={0};
                snprintf(name,sizeof(name),"%s/etc/banana/sm7750-shared-core-prototype-scope",root);
                int scope=open(name,O_RDONLY|O_NOFOLLOW|O_CLOEXEC);
                assert(scope>=0 && read(scope,buf,sizeof(buf)-1)>0 && strstr(buf,"physical_tested=false"));
                close(scope);
                assert(!umount2(root,UMOUNT_NOFOLLOW));
            } else {
                const char *errors[]={"","","digest","media","post-mount","backing"};
                assert(!chosen && why && !strcmp(why,errors[mode]));
                assert(f.calls==(mode==4?3:2));
            }
            assert(!stat(root,&st) && st.st_dev==base.st_dev);
        }
    }
    close(disk);close(file);assert(!rmdir(root));
    puts("PASS A/B preference, single retry, both rejected and changed media");
}
