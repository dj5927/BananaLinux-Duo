/* SPDX-License-Identifier: GPL-3.0-or-later
 * Dormant native GBADS canonical SRAM writer. Private memfd working
 * copy; verified snapshot -> same-directory fsynced temp -> replacement.
 * A failure never silently imports a file. Existing bytes are retained
 * in an explicit recovery backup until directory fsync proves commit.
 *
 * One cooperative writer. POSIX rename cannot compare inode atomically:
 * uncoordinated external writers are NOT covered by this source pilot.
 * No activation until shared frontends cooperate and exFAT proof exists.
 */
#ifndef GBADS_NATIVE_SAVE_TX_H
#define GBADS_NATIVE_SAVE_TX_H
#include <errno.h>
#include <fcntl.h>
#include <stdbool.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/file.h>
#include <sys/mman.h>
#include <sys/stat.h>
#include <sys/syscall.h>
#include <unistd.h>
#include <limits.h>
/* Test hooks default to real syscalls and are not environment controls. */
#ifndef GBADS_TX_FSYNC
#define GBADS_TX_FSYNC fsync
#endif
#ifndef GBADS_TX_RENAME
#define GBADS_TX_RENAME renameat
#endif
#define GBADS_SAVE_MAX 131072u
#define GBADS_TX_LOCK ".gbads-native.lock"
#define GBADS_TX_NEXT ".gbads-next.tmp"
#define GBADS_TX_BACKUP ".gbads-recovery.raw"
#define GBADS_TX_META ".gbads-recovery.meta"
struct gbads_save_tx {
 int dir,lock,work;
 char name[256];
 bool exists;
 const char *phase;
 struct stat expected;
 size_t length;
 uint8_t baseline[GBADS_SAVE_MAX];
};
static inline bool gbads_save_size(size_t n){
 return n==512||n==8192||n==32768||n==65536||n==131072;
}
static inline bool gbads_write_all(int fd,const void *p,size_t n){
 size_t off=0;while(off<n){ssize_t z=write(fd,(const uint8_t*)p+off,n-off);
  if(z<0&&errno==EINTR)continue;
  if(z<=0)return false;
  off+=(size_t)z;
 }return true;
}
static inline bool gbads_read_all(int fd,void *p,size_t n){
 size_t off=0;while(off<n){ssize_t z=pread(fd,(uint8_t*)p+off,n-off,(off_t)off);
  if(z<0&&errno==EINTR)continue;
  if(z<=0)return false;
  off+=(size_t)z;
 }return true;
}
static inline bool gbads_stat_same(const struct stat *a,const struct stat *b){
 return a->st_dev==b->st_dev&&a->st_ino==b->st_ino&&a->st_size==b->st_size&&
  a->st_mtim.tv_sec==b->st_mtim.tv_sec&&a->st_mtim.tv_nsec==b->st_mtim.tv_nsec&&
  a->st_ctim.tv_sec==b->st_ctim.tv_sec&&a->st_ctim.tv_nsec==b->st_ctim.tv_nsec;
}
static inline bool gbads_fd_snapshot(int fd,uint8_t *bytes,size_t *n,struct stat *out){
 struct stat a,b;if(fstat(fd,&a)||!S_ISREG(a.st_mode)||a.st_size<0||a.st_size>GBADS_SAVE_MAX)return false;
 size_t len=(size_t)a.st_size;
 if(len&&!gbads_save_size(len))return false;
 if(!gbads_read_all(fd,bytes,len)||fstat(fd,&b)||!gbads_stat_same(&a,&b))return false;
 *n=len;if(out)*out=b;return true;
}
/* Open all directory components with O_NOFOLLOW. No symlink ancestors. */
static inline int gbads_open_save_dir(const char *path,char name[256]){
 if(!path||path[0]!='/'||strlen(path)>=PATH_MAX)return -1;
 char copy[PATH_MAX];strcpy(copy,path);
 char *last=strrchr(copy,'/');if(!last||last==copy||!last[1]||strlen(last+1)>=256)return -1;
 strcpy(name,last+1);size_t len=strlen(name);
 if(len<5||strcmp(name+len-4,".srm")||!strcmp(name,".srm")||name[0]=='.'||strchr(name,'\n')||strchr(name,'\r'))return -1;
 *last=0;int fd=open("/",O_RDONLY|O_DIRECTORY|O_CLOEXEC);if(fd<0)return -1;
 char *p=copy+1;
 while(*p){char *slash=strchr(p,'/');if(slash)*slash=0;
  if(!*p||!strcmp(p,".")||!strcmp(p,"..")){close(fd);return -1;}
  int next=openat(fd,p,O_RDONLY|O_DIRECTORY|O_NOFOLLOW|O_CLOEXEC);close(fd);
  if(next<0)return -1;
  fd=next;if(!slash)break;p=slash+1;
 }
 return fd;
}
static inline bool gbads_absent(int dir,const char *name){
 struct stat st;return fstatat(dir,name,&st,AT_SYMLINK_NOFOLLOW)<0&&errno==ENOENT;
}
static inline void gbads_tx_close(struct gbads_save_tx *t){
 if(!t)return;
 if(t->work>=0)close(t->work);
 if(t->lock>=0)close(t->lock);
 if(t->dir>=0)close(t->dir);
 t->work=t->lock=t->dir=-1;
}
/* Compare exact previous owner identity and bytes; never choose by mtime.
 * Does not solve a noncooperating writer between check and rename. */
static inline bool gbads_tx_unchanged(struct gbads_save_tx *t){
 if(!t->exists)return gbads_absent(t->dir,t->name);
 int fd=openat(t->dir,t->name,O_RDONLY|O_NOFOLLOW|O_CLOEXEC|O_NONBLOCK);
 if(fd<0)return false;
 uint8_t data[GBADS_SAVE_MAX];size_t n=0;struct stat st;
 bool ok=gbads_fd_snapshot(fd,data,&n,&st)&&gbads_stat_same(&st,&t->expected)&&
  n==t->length&&!memcmp(data,t->baseline,n);close(fd);return ok;
}
static inline bool gbads_tx_open(struct gbads_save_tx *t,const char *path){
 memset(t,0,sizeof *t);t->dir=t->lock=t->work=-1;
 t->dir=gbads_open_save_dir(path,t->name);if(t->dir<0)return false;
 t->lock=openat(t->dir,GBADS_TX_LOCK,O_RDWR|O_CREAT|O_NOFOLLOW|O_CLOEXEC|O_NONBLOCK,0600);
 struct stat st;
 if(t->lock<0||fstat(t->lock,&st)||!S_ISREG(st.st_mode)||st.st_nlink!=1||flock(t->lock,LOCK_EX|LOCK_NB))goto fail;
 if(!gbads_absent(t->dir,GBADS_TX_NEXT)||!gbads_absent(t->dir,GBADS_TX_BACKUP)||!gbads_absent(t->dir,GBADS_TX_META))goto fail;
 int fd=openat(t->dir,t->name,O_RDONLY|O_NOFOLLOW|O_CLOEXEC|O_NONBLOCK);
 if(fd>=0){
  bool ok=gbads_fd_snapshot(fd,t->baseline,&t->length,&t->expected)&&t->length&&t->expected.st_nlink==1;
  close(fd);if(!ok)goto fail;t->exists=true;
 }else if(errno!=ENOENT)goto fail;
 t->work=(int)syscall(SYS_memfd_create,"gbads-private-sram",MFD_CLOEXEC);
 if(t->work<0||!gbads_write_all(t->work,t->baseline,t->length)||lseek(t->work,0,SEEK_SET)<0)goto fail;
 if(!gbads_tx_unchanged(t))goto fail;
 return true;
fail:gbads_tx_close(t);return false;
}
static inline bool gbads_tx_create_synced(int dir,const char *name,const void *p,size_t n){
 int fd=openat(dir,name,O_WRONLY|O_CREAT|O_EXCL|O_NOFOLLOW|O_CLOEXEC,0600);
 if(fd<0)return false;
 bool ok=gbads_write_all(fd,p,n)&&GBADS_TX_FSYNC(fd)==0;
 if(close(fd))ok=false;
 /* On failure leave the uniquely-owned recovery/temp visible. Never
  * delete a preexisting file or pretend the attempted bytes are durable. */
 return ok;
}
static inline bool gbads_tx_commit(struct gbads_save_tx *t,const uint8_t *bytes,size_t n){
 t->phase="snapshot validation";
 if(!n)return !t->exists; /* no cartridge save: don't create or truncate */
 if(!gbads_save_size(n)||n<t->length){errno=EINVAL;return false;}
 t->phase="canonical identity check";
 if(!gbads_tx_unchanged(t)){errno=ESTALE;return false;}
 if(t->exists&&n==t->length&&!memcmp(bytes,t->baseline,n))return true;
 t->phase="recovery conflict check";
 if(!gbads_absent(t->dir,GBADS_TX_NEXT)||!gbads_absent(t->dir,GBADS_TX_BACKUP)||!gbads_absent(t->dir,GBADS_TX_META)){errno=EEXIST;return false;}
 char meta[512];int k=snprintf(meta,sizeof meta,"GBADS recovery v1\nname=%s\nold=%s\nold_bytes=%zu\nnew_bytes=%zu\n",
  t->name,t->exists?"present":"absent",t->length,n);
 if(k<=0||(size_t)k>=sizeof meta)return false;
 t->phase="recovery metadata write/fsync";
 if(!gbads_tx_create_synced(t->dir,GBADS_TX_META,meta,(size_t)k))return false;
 t->phase="old raw backup write/fsync";
 if(t->exists&&!gbads_tx_create_synced(t->dir,GBADS_TX_BACKUP,t->baseline,t->length))return false;
 t->phase="candidate write/fsync";
 if(!gbads_tx_create_synced(t->dir,GBADS_TX_NEXT,bytes,n))return false;
 t->phase="prepublication directory fsync";
 if(GBADS_TX_FSYNC(t->dir))return false;
 t->phase="prepublication identity recheck";
 if(!gbads_tx_unchanged(t)){errno=ESTALE;return false;}
 // New name never replaces an unexpected file. Existing replacement
 // is atomic under cooperative single-writer ownership; backup retained.
 t->phase="atomic publication";
 int ret=t->exists?GBADS_TX_RENAME(t->dir,GBADS_TX_NEXT,t->dir,t->name):
  (int)syscall(SYS_renameat2,t->dir,GBADS_TX_NEXT,t->dir,t->name,1u /* RENAME_NOREPLACE */);
 if(ret)return false;
 t->phase="postpublication directory fsync";
 if(GBADS_TX_FSYNC(t->dir))return false;
 t->phase="published raw verification";
 int fd=openat(t->dir,t->name,O_RDONLY|O_NOFOLLOW|O_CLOEXEC|O_NONBLOCK);
 uint8_t check[GBADS_SAVE_MAX];size_t nn=0;struct stat st;
 bool ok=fd>=0&&gbads_fd_snapshot(fd,check,&nn,&st)&&nn==n&&!memcmp(check,bytes,n);
 if(fd>=0)close(fd);
 if(!ok)return false;
 t->phase="durable recovery cleanup";
 if(t->exists&&unlinkat(t->dir,GBADS_TX_BACKUP,0))return false;
 if(unlinkat(t->dir,GBADS_TX_META,0)||GBADS_TX_FSYNC(t->dir))return false;
 memcpy(t->baseline,bytes,n);t->length=n;t->expected=st;t->exists=true;
 return true;
}
#endif
