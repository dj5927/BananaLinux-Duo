/* SPDX-License-Identifier: MIT */
#ifndef BANANA_QT_PARENT_BRIDGE_WIRE_H
#define BANANA_QT_PARENT_BRIDGE_WIRE_H
/* Include after defining _GNU_SOURCE. Fixed Linux local IPC, not a device API. */
#include <errno.h>
#include <fcntl.h>
#include <stdbool.h>
#include <stdint.h>
#include <stdlib.h>
#include <string.h>
#include <sys/socket.h>
#include <sys/stat.h>
#include <sys/types.h>
#include <sys/un.h>
#include <unistd.h>

#define BQ_FRAME_BYTES 56u
#define BQ_CONTROL_BYTES 40u
#define BQ_MAX_BUFFER (8u*1024u*1024u)
#define BQ_XRGB8888 UINT32_C(0x34325258)
#define BQ_FRAME_READY 1u
#define BQ_STOPPED 2u
#define BQ_SESSION_READY 3u
#define BQ_KEY 1u
#define BQ_POINT 2u
#define BQ_BUTTON 3u
#define BQ_STOP 4u
#define BQ_CAPTURE 5u
#define BQ_KEY_UP 1u
#define BQ_KEY_DOWN 2u
#define BQ_KEY_LEFT 3u
#define BQ_KEY_RIGHT 4u
#define BQ_KEY_CONFIRM 5u
#define BQ_KEY_CANCEL 6u
#define BQ_KEY_TAB 7u
#define BQ_KEY_BACKTAB 8u
#define BQ_BUTTON_LEFT 1u

struct bq_geometry { uint32_t width,height,stride,bytes; };
struct bq_control { uint8_t kind; uint64_t seq; uint32_t a,b; };
struct bq_peer { pid_t pid; uid_t uid; gid_t gid; };

static inline uint32_t bq_get32(const uint8_t *p)
{
    return ((uint32_t)p[0])|((uint32_t)p[1]<<8)|((uint32_t)p[2]<<16)|((uint32_t)p[3]<<24);
}
static inline uint64_t bq_get64(const uint8_t *p)
{
    return (uint64_t)bq_get32(p)|((uint64_t)bq_get32(p+4)<<32);
}
static inline void bq_put32(uint8_t *p,uint32_t n)
{
    for(unsigned i=0;i<4;i++)p[i]=(uint8_t)(n>>(8*i));
}
static inline void bq_put64(uint8_t *p,uint64_t n)
{
    bq_put32(p,(uint32_t)n);bq_put32(p+4,(uint32_t)(n>>32));
}

static inline bool bq_geometry_init(struct bq_geometry *g,uint32_t w,uint32_t h)
{
    uint64_t bytes=(uint64_t)w*h*4u;
    if(!w||!h||w>2048u||h>2048u||bytes>BQ_MAX_BUFFER)return false;
    *g=(struct bq_geometry){w,h,w*4u,(uint32_t)bytes};return true;
}

static inline bool bq_uint_env(const char *name,uint32_t lo,uint32_t hi,uint32_t *out)
{
    const unsigned char *s=(const unsigned char *)getenv(name);uint64_t n=0;
    if(!s||!*s)return false;
    for(;*s;s++){
        if(*s<'0'||*s>'9')return false;
        n=n*10u+(unsigned)(*s-'0');
        if(n>hi)return false;
    }
    if(n<lo)return false;
    *out=(uint32_t)n;return true;
}

static inline int bq_hex_digit(char c)
{
    if(c>='0'&&c<='9')return c-'0';
    if(c>='a'&&c<='f')return c-'a'+10;
    return -1;
}

static inline bool bq_generation_env(uint8_t gen[16])
{
    const char *s=getenv("BANANA_QT_GENERATION");bool any=false;
    if(!s||strlen(s)!=32)return false;
    for(unsigned i=0;i<16;i++){
        int a=bq_hex_digit(s[2*i]),b=bq_hex_digit(s[2*i+1]);
        if(a<0||b<0)return false;
        gen[i]=(uint8_t)((a<<4)|b);any|=gen[i]!=0;
    }
    return any;
}

static inline bool bq_parent_env(struct bq_peer *peer)
{
    uint32_t p;
    if(!bq_uint_env("BANANA_QT_PARENT_PID",2,INT32_MAX,&p)||getppid()!=(pid_t)p)return false;
    *peer=(struct bq_peer){(pid_t)p,getuid(),getgid()};return true;
}

static inline bool bq_fd_env(const char *name,int *fd)
{
    uint32_t n;
    if(!bq_uint_env(name,3,INT32_MAX,&n)||fcntl((int)n,F_GETFD)<0)return false;
    *fd=(int)n;return true;
}

static inline bool bq_unix_fd(int fd,int type)
{
    int got=0;socklen_t len=sizeof got;
    struct sockaddr_un a,b;socklen_t alen=sizeof a,blen=sizeof b;
    if(getsockopt(fd,SOL_SOCKET,SO_TYPE,&got,&len)||got!=type||
       getsockname(fd,(struct sockaddr*)&a,&alen)||getpeername(fd,(struct sockaddr*)&b,&blen)||
       a.sun_family!=AF_UNIX||b.sun_family!=AF_UNIX)return false;
    int flags=fcntl(fd,F_GETFD);
    return flags>=0&&fcntl(fd,F_SETFD,flags|FD_CLOEXEC)==0;
}

static inline bool bq_passcred(int fd)
{
    int on=1;return setsockopt(fd,SOL_SOCKET,SO_PASSCRED,&on,sizeof on)==0;
}

static inline bool bq_memfd_ok(int fd,const struct bq_geometry *g)
{
    struct stat st;int seals=fcntl(fd,F_GET_SEALS);
    int need=F_SEAL_GROW|F_SEAL_SHRINK|F_SEAL_SEAL;
    return !fstat(fd,&st)&&S_ISREG(st.st_mode)&&st.st_size==(off_t)g->bytes&&
           seals>=0&&(seals&need)==need;
}

static inline bool bq_ctl_decode(const uint8_t raw[BQ_CONTROL_BYTES],const uint8_t gen[16],
                                 uint64_t previous,struct bq_control *out)
{
    if(memcmp(raw,"BQC1",4)||raw[4]!=1||raw[6]||raw[7]||memcmp(raw+8,gen,16)||
       previous==UINT64_MAX||bq_get64(raw+24)!=previous+1)return false;
    *out=(struct bq_control){raw[5],bq_get64(raw+24),bq_get32(raw+32),bq_get32(raw+36)};
    return out->kind>=BQ_KEY&&out->kind<=BQ_CAPTURE;
}

static inline void bq_ctl_encode(uint8_t raw[BQ_CONTROL_BYTES],const uint8_t gen[16],
                                 uint8_t kind,uint64_t seq,uint32_t a,uint32_t b)
{
    memset(raw,0,BQ_CONTROL_BYTES);memcpy(raw,"BQC1",4);raw[4]=1;raw[5]=kind;
    memcpy(raw+8,gen,16);bq_put64(raw+24,seq);bq_put32(raw+32,a);bq_put32(raw+36,b);
}

static inline void bq_frame_encode(uint8_t raw[BQ_FRAME_BYTES],const uint8_t gen[16],
                                   uint8_t kind,uint64_t seq,const struct bq_geometry *g)
{
    memset(raw,0,BQ_FRAME_BYTES);memcpy(raw,"BQF1",4);raw[4]=1;raw[5]=kind;
    memcpy(raw+8,gen,16);bq_put64(raw+24,seq);
    if((kind==BQ_FRAME_READY||kind==BQ_SESSION_READY)&&g){
        bq_put32(raw+32,g->width);bq_put32(raw+36,g->height);bq_put32(raw+40,g->stride);
        bq_put32(raw+44,BQ_XRGB8888);bq_put64(raw+48,kind==BQ_FRAME_READY?g->bytes:0);
    }
}

/* Exactly one packet and per-message kernel credentials. No descriptor
 * ingress on this control channel. 0=would block, -1=closed/invalid, 1=valid. */
static inline int bq_receive(int fd,uint8_t *raw,size_t len,const struct bq_peer *peer)
{
    union {struct cmsghdr align;uint8_t bytes[CMSG_SPACE(sizeof(struct ucred))+CMSG_SPACE(8*sizeof(int))];} ancillary;
    struct iovec io={raw,len};
    struct msghdr msg={.msg_iov=&io,.msg_iovlen=1,.msg_control=ancillary.bytes,.msg_controllen=sizeof ancillary.bytes};
    ssize_t n;
    do{n=recvmsg(fd,&msg,MSG_DONTWAIT|MSG_CMSG_CLOEXEC);}while(n<0&&errno==EINTR);
    if(n<0&&(errno==EAGAIN||errno==EWOULDBLOCK))return 0;
    if(n<0)return -1;
    bool valid=n>0&&(size_t)n==len&&!(msg.msg_flags&(MSG_TRUNC|MSG_CTRUNC));
    unsigned nc=0;
    for(struct cmsghdr *c=CMSG_FIRSTHDR(&msg);c;c=CMSG_NXTHDR(&msg,c)){
        if(c->cmsg_level==SOL_SOCKET&&c->cmsg_type==SCM_CREDENTIALS&&c->cmsg_len==CMSG_LEN(sizeof(struct ucred))){
            struct ucred u;memcpy(&u,CMSG_DATA(c),sizeof u);nc++;
            if(u.pid!=peer->pid||u.uid!=peer->uid||u.gid!=peer->gid)valid=false;
        }else if(c->cmsg_level==SOL_SOCKET&&c->cmsg_type==SCM_RIGHTS&&c->cmsg_len>=CMSG_LEN(0)){
            size_t bytes=c->cmsg_len-CMSG_LEN(0);
            for(size_t i=0;i+sizeof(int)<=bytes;i+=sizeof(int)){
                int unexpected;memcpy(&unexpected,CMSG_DATA(c)+i,sizeof unexpected);close(unexpected);
            }
            valid=false;
        }else valid=false;
    }
    return valid&&nc==1?1:-1;
}

static inline bool bq_send(int fd,const uint8_t *raw,size_t len)
{
    ssize_t n;do{n=send(fd,raw,len,MSG_NOSIGNAL|MSG_DONTWAIT);}while(n<0&&errno==EINTR);
    return n==(ssize_t)len;
}
#endif

