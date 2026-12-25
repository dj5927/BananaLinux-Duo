/* SPDX-License-Identifier: MIT */
#define _GNU_SOURCE
#include "bridge-wire.h"
#include <assert.h>
#include <dirent.h>
#include <poll.h>
#include <stdio.h>
#include <sys/mman.h>
#include <sys/wait.h>

static void readable(int fd)
{
    struct pollfd p={fd,POLLIN,0};assert(poll(&p,1,3000)==1&&(p.revents&POLLIN));
}

static unsigned descriptors(void)
{
    DIR *d=opendir("/proc/self/fd");assert(d);
    unsigned n=0;struct dirent *e;
    while((e=readdir(d)))if(e->d_name[0]!='.')n++;
    closedir(d);return n;
}

int main(void)
{
    const uint8_t gen[16]={1,2,3,4};
    struct bq_geometry g;assert(!bq_geometry_init(&g,2048,2048));
    assert(bq_geometry_init(&g,16,12)&&g.bytes==768&&g.stride==64);
    uint8_t ctl[BQ_CONTROL_BYTES],frame[BQ_FRAME_BYTES];
    struct bq_control c;
    bq_ctl_encode(ctl,gen,BQ_CAPTURE,1,0,0);
    assert(bq_ctl_decode(ctl,gen,0,&c)&&c.kind==BQ_CAPTURE&&c.seq==1&&!c.a&&!c.b);
    assert(!bq_ctl_decode(ctl,gen,1,&c));
    ctl[6]=1;assert(!bq_ctl_decode(ctl,gen,0,&c));ctl[6]=0;
    ctl[5]=254;assert(!bq_ctl_decode(ctl,gen,0,&c));ctl[5]=BQ_CAPTURE;
    ctl[8]^=1;assert(!bq_ctl_decode(ctl,gen,0,&c));ctl[8]^=1;
    bq_frame_encode(frame,gen,BQ_SESSION_READY,0,&g);
    assert(!memcmp(frame,"BQF1",4)&&frame[5]==BQ_SESSION_READY&&bq_get64(frame+24)==0&&
           bq_get32(frame+32)==16&&bq_get32(frame+36)==12&&bq_get32(frame+40)==64&&
           bq_get32(frame+44)==BQ_XRGB8888&&bq_get64(frame+48)==0);
    bq_frame_encode(frame,gen,BQ_FRAME_READY,1,&g);
    assert(frame[5]==BQ_FRAME_READY&&bq_get64(frame+48)==768);
    bq_frame_encode(frame,gen,BQ_STOPPED,2,&g);
    assert(frame[5]==BQ_STOPPED&&bq_get64(frame+24)==2&&!bq_get64(frame+48)&&!bq_get32(frame+32));

    int fd=memfd_create("banana-test-only",MFD_CLOEXEC|MFD_ALLOW_SEALING);
    assert(fd>=0&&!ftruncate(fd,g.bytes)&&!fcntl(fd,F_ADD_SEALS,F_SEAL_GROW|F_SEAL_SHRINK|F_SEAL_SEAL));
    assert(bq_memfd_ok(fd,&g)&&ftruncate(fd,g.bytes+4)<0);
    int sock[2];assert(!socketpair(AF_UNIX,SOCK_SEQPACKET|SOCK_CLOEXEC,0,sock));
    assert(bq_unix_fd(sock[0],SOCK_SEQPACKET)&&!bq_unix_fd(sock[0],SOCK_STREAM)&&bq_passcred(sock[0]));
    pid_t pid=fork();assert(pid>=0);
    if(pid==0){
        close(sock[0]);
        unsigned char pixels[768];memset(pixels,0x39,sizeof pixels);
        if(pwrite(fd,pixels,sizeof pixels,0)!=(ssize_t)sizeof pixels)_exit(20);
        bq_frame_encode(frame,gen,BQ_FRAME_READY,1,&g);
        if(!bq_send(sock[1],frame,sizeof frame))_exit(21);
        _exit(0);
    }
    close(sock[1]);readable(sock[0]);
    struct bq_peer peer={pid,getuid(),getgid()};
    assert(bq_receive(sock[0],frame,sizeof frame,&peer)==1&&frame[5]==BQ_FRAME_READY&&bq_get64(frame+24)==1);
    unsigned char pixels[768];assert(pread(fd,pixels,sizeof pixels,0)==(ssize_t)sizeof pixels);
    for(size_t i=0;i<sizeof pixels;i++)assert(pixels[i]==0x39);
    int status;assert(waitpid(pid,&status,0)==pid&&WIFEXITED(status)&&WEXITSTATUS(status)==0);
    close(sock[0]);

    assert(!socketpair(AF_UNIX,SOCK_SEQPACKET|SOCK_CLOEXEC,0,sock)&&bq_passcred(sock[0]));
    peer=(struct bq_peer){getpid(),getuid(),getgid()};
    assert(bq_send(sock[1],ctl,sizeof ctl));readable(sock[0]);
    assert(bq_receive(sock[0],ctl,sizeof ctl,&peer)==1);
    struct bq_peer wrong={getpid()+1,getuid(),getgid()};
    assert(bq_send(sock[1],ctl,sizeof ctl));readable(sock[0]);
    assert(bq_receive(sock[0],ctl,sizeof ctl,&wrong)==-1);
    union {struct cmsghdr align;uint8_t bytes[CMSG_SPACE(sizeof(int))];} ancillary;
    struct iovec io={ctl,sizeof ctl};
    struct msghdr msg={.msg_iov=&io,.msg_iovlen=1,.msg_control=ancillary.bytes,.msg_controllen=sizeof ancillary.bytes};
    struct cmsghdr *cms=CMSG_FIRSTHDR(&msg);cms->cmsg_level=SOL_SOCKET;cms->cmsg_type=SCM_RIGHTS;cms->cmsg_len=CMSG_LEN(sizeof(int));
    memcpy(CMSG_DATA(cms),&fd,sizeof fd);
    unsigned before=descriptors();
    assert(sendmsg(sock[1],&msg,0)==(ssize_t)sizeof ctl);readable(sock[0]);
    assert(bq_receive(sock[0],ctl,sizeof ctl,&peer)==-1&&descriptors()==before);
    io.iov_len=0;assert(sendmsg(sock[1],&msg,0)==0);readable(sock[0]);
    assert(bq_receive(sock[0],ctl,sizeof ctl,&peer)==-1&&descriptors()==before);
    uint8_t long_packet[BQ_CONTROL_BYTES+1]={0};
    assert(send(sock[1],long_packet,sizeof long_packet,0)==(ssize_t)sizeof long_packet);readable(sock[0]);
    assert(bq_receive(sock[0],ctl,sizeof ctl,&peer)==-1);
    close(sock[0]);close(sock[1]);close(fd);
    puts("PASS actual fixed wire, memfd seals/frame, forked kernel credentials, foreign FD/zero/truncated refusal");
    return 0;
}

