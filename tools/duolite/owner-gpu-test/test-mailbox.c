// Host synthetic test of the private raw frame mailbox (not emulator timing).
#define _GNU_SOURCE
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <assert.h>
#include <unistd.h>
#include <sys/mman.h>
#include <sys/wait.h>
#include <fcntl.h>
#include <sched.h>
enum { N=640*360*4,OFF=64 };
int main(void){
    int fd=memfd_create("test-mailbox",MFD_ALLOW_SEALING|MFD_CLOEXEC);
    assert(fd>=0 && ftruncate(fd,N+OFF)==0);
    assert(fcntl(fd,F_ADD_SEALS,F_SEAL_GROW|F_SEAL_SHRINK|F_SEAL_SEAL)==0);
    assert(ftruncate(fd,N+OFF+1)!=0);
    unsigned char *p=mmap(NULL,N+OFF,PROT_READ|PROT_WRITE,MAP_SHARED,fd,0);
    assert(p!=MAP_FAILED);
    uint64_t *seq=(uint64_t*)p;
    pid_t child=fork();assert(child>=0);
    if(!child){
        for(uint64_t i=1;i<=100;i++){
            uint64_t next=i*2-1;
            __atomic_store_n(seq,next,__ATOMIC_SEQ_CST);
            memset(p+OFF,(unsigned char)i,N);
            __atomic_store_n(seq,next+1,__ATOMIC_RELEASE);
            usleep(500);
        }
        _exit(0);
    }
    unsigned char *pixels=malloc(N);assert(pixels);
    uint64_t last=0;
    int good=0;
    while(last<200){
        uint64_t a=__atomic_load_n(seq,__ATOMIC_ACQUIRE);
        if(!a || (a&1) || a==last){sched_yield();continue;}
        memcpy(pixels,p+OFF,N);
        __atomic_thread_fence(__ATOMIC_SEQ_CST);
        uint64_t b=__atomic_load_n(seq,__ATOMIC_ACQUIRE);
        if(a!=b || (b&1))continue;
        for(size_t k=0;k<N;k++)assert(pixels[k]==(unsigned char)(b/2));
        last=b;good++;
    }
    int status=0;assert(waitpid(child,&status,0)==child && WIFEXITED(status) && WEXITSTATUS(status)==0);
    assert(good>0);
    printf("PASS sealed-size mailbox: %d coherent frames, final sequence %llu\n",good,(unsigned long long)last);
    free(pixels);munmap(p,N+OFF);close(fd);return 0;
}
