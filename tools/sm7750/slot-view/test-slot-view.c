#define _GNU_SOURCE
#include "slot-view.h"
#include <assert.h>
#include <stdio.h>
#include <stdlib.h>
#include <sys/sysmacros.h>

static void test_status(const struct loop_config *plan)
{
    struct stat back = {.st_mode=S_IFBLK, .st_dev=19, .st_ino=234,
                        .st_rdev=makedev(179,3)};
    dev_t loop = makedev(7,2);
    struct loop_info64 observed = plan->info;
    observed.lo_inode = back.st_ino;
    observed.lo_device = back.st_dev;
    observed.lo_rdevice = back.st_rdev;
    uint64_t cap = plan->info.lo_sizelimit;
#define CHECK(ro,dev) view_matches(plan,&back,&observed,cap,ro,loop,dev)
    assert(CHECK(1,loop));
    assert(!CHECK(0,loop) && !CHECK(1,back.st_rdev));
    cap -= 4096;
    assert(!CHECK(1,loop));
    cap += 4096;
#define ALTER(field) do { observed.field ^= 1; assert(!CHECK(1,loop)); observed.field ^= 1; } while (0)
    ALTER(lo_inode); ALTER(lo_device); ALTER(lo_rdevice);
    ALTER(lo_flags); ALTER(lo_offset); ALTER(lo_sizelimit);
    observed.lo_flags = LO_FLAGS_READ_ONLY;
    assert(!CHECK(1,loop));
}

int main(int argc, char **argv)
{
    assert(argc == 6);
    int fd = open(argv[1],O_RDONLY|O_NOFOLLOW|O_CLOEXEC|O_NONBLOCK);
    struct stat st;
    assert(fd >= 0 && !fstat(fd,&st) && S_ISREG(st.st_mode));
    assert(st.st_size == 2*REGION_BYTES);
    struct loop_config plan;
    for (int n=0;n<2;n++) {
        struct slot_pin pin = {.slot=(char)('A'+n), .bytes=strtoull(argv[2+2*n],NULL,10)};
        const char *hex=argv[3+2*n];
        assert(strlen(hex)==64 && strspn(hex,"0123456789abcdef")==64);
        for (int i=0;i<32;i++) assert(sscanf(hex+2*i,"%2hhx",&pin.digest[i])==1);
        assert(!view_plan(fd,st.st_size-1,&pin,&plan));
        assert(view_plan(fd,st.st_size,&pin,&plan));
        assert(plan.fd==(unsigned)fd && plan.info.lo_offset==n*REGION_BYTES);
        assert(plan.info.lo_sizelimit==pin.bytes && plan.info.lo_flags==VIEW_FLAGS);
        test_status(&plan);
        assert(check_view_bytes(fd,plan.info.lo_offset,&pin));
        assert(!check_view_bytes(fd,(1-n)*REGION_BYTES,&pin));
        printf("PASS slot %c bytes %llu\n",pin.slot,(unsigned long long)pin.bytes);
        fflush(stdout);
    }
    struct slot_pin bad={.slot='X',.bytes=4096};
    assert(!view_plan(fd,st.st_size,&bad,&plan));
    bad.slot='A';
    uint64_t sizes[]={0,4095,REGION_BYTES+4096,UINT64_MAX};
    for (unsigned i=0;i<4;i++) {
        bad.bytes=sizes[i];
        assert(!view_plan(fd,st.st_size,&bad,&plan));
    }
    close(fd);
    return 0;
}
