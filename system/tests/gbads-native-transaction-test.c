#define _GNU_SOURCE
#include <assert.h>
#include <stdio.h>
#include <sys/types.h>
#include <sys/stat.h>
#include <fcntl.h>
#include <unistd.h>
#include <stdbool.h>
#include <errno.h>
static int failures_at,fsync_count;
static bool rename_fail;
static int fail_fsync(int fd){if(++fsync_count==failures_at){errno=EIO;return -1;}return fsync(fd);}
static int fail_rename(int a,const char*b,int c,const char*d){
 if(rename_fail){errno=EIO;return -1;}return renameat(a,b,c,d);
}
#define GBADS_TX_FSYNC fail_fsync
#define GBADS_TX_RENAME fail_rename
#include "gbads-native-transaction-vfile.h"
static void fill(const char *p,size_t n,uint8_t val){
 int f=open(p,O_WRONLY|O_CREAT|O_TRUNC,0600);assert(f>=0);uint8_t b[4096];memset(b,val,sizeof b);
 for(size_t at=0;at<n;at+=sizeof b){size_t z=n-at<sizeof b?n-at:sizeof b;assert(write(f,b,z)==(ssize_t)z);}assert(!close(f));
}
static void verify_file(const char *p,size_t n,uint8_t first,uint8_t last){
 int f=open(p,O_RDONLY);assert(f>=0);struct stat s;assert(!fstat(f,&s)&&s.st_size==(off_t)n);
 uint8_t b;assert(pread(f,&b,1,0)==1&&b==first);assert(pread(f,&b,1,n-1)==1&&b==last);close(f);
}
static void remove_recovery(const char *dir){
 char path[PATH_MAX];for(unsigned i=0;i<3;i++){
  const char *names[]={GBADS_TX_NEXT,GBADS_TX_BACKUP,GBADS_TX_META};
  snprintf(path,sizeof path,"%s/%s",dir,names[i]);if(unlink(path))assert(errno==ENOENT);
 }
}
#ifdef GBADS_TEST_MOCK_VFILE
/* Same upstream VFile ABI, POSIX fd mapping only. The private workflow
 * links this fixture to actual native libmgba instead of these mocks. */
struct MockVFile{struct VFile v;int fd;};
static int mfd(struct VFile*v){return ((struct MockVFile*)v)->fd;}
static bool mclose(struct VFile*v){int r=close(mfd(v));free(v);return r==0;}
static off_t mseek(struct VFile*v,off_t o,int w){return lseek(mfd(v),o,w);}
static ssize_t mread(struct VFile*v,void*p,size_t n){return read(mfd(v),p,n);}
static ssize_t mline(struct VFile*v,char*p,size_t n){return mread(v,p,n);}
static ssize_t mwrite(struct VFile*v,const void*p,size_t n){return write(mfd(v),p,n);}
static void *mmapf(struct VFile*v,size_t n,int f){(void)f;void*p=mmap(NULL,n,PROT_READ|PROT_WRITE,MAP_SHARED,mfd(v),0);return p==MAP_FAILED?NULL:p;}
static void munmapf(struct VFile*v,void*p,size_t n){(void)v;munmap(p,n);}
static void mtrunc(struct VFile*v,size_t n){assert(!ftruncate(mfd(v),n));}
static ssize_t msize(struct VFile*v){struct stat st;assert(!fstat(mfd(v),&st));return st.st_size;}
static bool msyncf(struct VFile*v,void*p,size_t n){(void)p;(void)n;return fsync(mfd(v))==0;}
struct VFile *VFileFromFD(int fd){
 struct MockVFile*m=calloc(1,sizeof*m);if(!m)return NULL;m->fd=fd;
 m->v=(struct VFile){mclose,mseek,mread,mline,mwrite,mmapf,munmapf,mtrunc,msize,msyncf};return &m->v;
}
#endif
int main(int argc,char **argv){
 assert(argc==2);char canonical[PATH_MAX],backup[PATH_MAX],meta[PATH_MAX];
 snprintf(canonical,sizeof canonical,"%s/game.srm",argv[1]);snprintf(backup,sizeof backup,"%s/%s",argv[1],GBADS_TX_BACKUP);
 snprintf(meta,sizeof meta,"%s/%s",argv[1],GBADS_TX_META);
 uint8_t bytes[GBADS_SAVE_MAX];memset(bytes,0x42,sizeof bytes);
 struct gbads_save_tx t,other;
 // Existing padded raw save: exclusive lock and old bytes preserved on
 // each prepublication fsync failure, even after candidate written.
 for(int fail=1;fail<=5;fail++){
  fill(canonical,sizeof bytes,0xE7);assert(gbads_tx_open(&t,canonical));assert(!gbads_tx_open(&other,canonical));
  failures_at=fail;fsync_count=0;assert(!gbads_tx_commit(&t,bytes,sizeof bytes));
  gbads_tx_close(&t);failures_at=0;
  if(fail<5)verify_file(canonical,sizeof bytes,0xE7,0xE7);
  else{verify_file(canonical,sizeof bytes,0x42,0x42);verify_file(backup,sizeof bytes,0xE7,0xE7);}
  assert(!access(meta,F_OK));assert(!gbads_tx_open(&other,canonical));
  remove_recovery(argv[1]); // synthetic test recovery cleanup only
 }
 fill(canonical,sizeof bytes,0xE7);assert(gbads_tx_open(&t,canonical));
 rename_fail=true;assert(!gbads_tx_commit(&t,bytes,sizeof bytes));rename_fail=false;gbads_tx_close(&t);
 verify_file(canonical,sizeof bytes,0xE7,0xE7);verify_file(backup,sizeof bytes,0xE7,0xE7);remove_recovery(argv[1]);
 assert(gbads_tx_open(&t,canonical));fill(canonical,sizeof bytes,0xA1);assert(!gbads_tx_commit(&t,bytes,sizeof bytes));
 gbads_tx_close(&t);verify_file(canonical,sizeof bytes,0xA1,0xA1);
 // New save: no empty file, no overwrite on absent collision.
 assert(!unlink(canonical));assert(gbads_tx_open(&t,canonical));
 assert(gbads_tx_commit(&t,bytes,0));assert(access(canonical,F_OK)<0);
 assert(gbads_tx_commit(&t,bytes,512));gbads_tx_close(&t);verify_file(canonical,512,0x42,0x42);
 // Actual transaction VFile adapter: unarmed failed load writes only
 // private memfd; armed partial mapping preserves padded tail.
 fill(canonical,sizeof bytes,0xE7);
 struct VFile*v=gbads_native_save_open(canonical);assert(v);
 uint8_t *map=v->map(v,512,MAP_WRITE);assert(map);map[0]=0x12;v->unmap(v,map,512);
 assert(v->close(v));verify_file(canonical,sizeof bytes,0xE7,0xE7);
 v=gbads_native_save_open(canonical);assert(v);gbads_native_save_arm(v);
 map=v->map(v,512,MAP_WRITE);assert(map);map[0]=0x34;map[511]=0x42;
 assert(v->sync(v,map,512));v->unmap(v,map,512);assert(v->close(v));verify_file(canonical,sizeof bytes,0x34,0xE7);
 // Sticky queued failure propagates at close and blocks new session.
 v=gbads_native_save_open(canonical);assert(v);gbads_native_save_arm(v);
 map=v->map(v,512,MAP_WRITE);assert(map);map[0]=0x99;failures_at=3;fsync_count=0;
 assert(v->sync(v,map,512));v->unmap(v,map,512);assert(!v->close(v));failures_at=0;
 assert(gbads_native_save_error_pending());verify_file(canonical,sizeof bytes,0x34,0xE7);
 verify_file(backup,sizeof bytes,0x34,0xE7);assert(!gbads_native_save_open(canonical));
 remove_recovery(argv[1]);puts("PASS native SRAM memfd transaction, old bytes/recovery on fsync/rename failures, unarmed load, async sticky close, padded tail");
}
