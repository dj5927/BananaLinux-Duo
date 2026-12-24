/* SPDX-License-Identifier: GPL-3.0-or-later
 * Native candidate VFile adapter. Captures a bounded immutable snapshot
 * on the game thread; fsync/rename on a dedicated worker. Never maps
 * canonical media into the emulation core. See transaction limitations.
 */
#ifndef GBADS_NATIVE_TRANSACTION_VFILE_H
#define GBADS_NATIVE_TRANSACTION_VFILE_H
#include "gbads-native-save-tx.h"
#include <pthread.h>
#include <mgba-util/vfs.h>
#ifndef ENABLE_VFS_FD
#error "Native transaction requires actual mGBA fd-backed VFile API"
#endif
static bool gbads_native_save_failed;
static inline void gbads_native_save_error(void){
 if(__atomic_exchange_n(&gbads_native_save_failed,true,__ATOMIC_ACQ_REL))return;
 fprintf(stderr,"GBADS native save failed; canonical/recovery bytes preserved where possible; no automatic import\n");
}
static inline bool gbads_native_save_error_pending(void){
 return __atomic_load_n(&gbads_native_save_failed,__ATOMIC_ACQUIRE);
}
struct gbads_native_vfile {
 struct VFile d;struct VFile *inner;struct gbads_save_tx tx;
 pthread_mutex_t lock;pthread_cond_t cond;pthread_t thread;
 bool started,pending,quit,armed,failed;
 uint8_t queued[GBADS_SAVE_MAX];size_t queued_size;
};
static void *gbads_native_save_worker(void *p){
 struct gbads_native_vfile *a=p;
 uint8_t bytes[GBADS_SAVE_MAX];
 pthread_mutex_lock(&a->lock);
 for(;;){
  while(!a->pending&&!a->quit)pthread_cond_wait(&a->cond,&a->lock);
  if(!a->pending||a->failed)break;
  size_t n=a->queued_size;memcpy(bytes,a->queued,n);a->pending=false;
  pthread_mutex_unlock(&a->lock);
  const bool ok=gbads_tx_commit(&a->tx,bytes,n);
  int err=errno;
  pthread_mutex_lock(&a->lock);
  if(!ok){
   fprintf(stderr,"GBADS save transaction phase: %s (errno=%d)\n",a->tx.phase?a->tx.phase:"unknown",err);
   a->failed=true;a->pending=false;gbads_native_save_error();break;
  }
 }
 pthread_mutex_unlock(&a->lock);return NULL;
}
static bool gbads_native_sync(struct VFile *v,void *buf,size_t size){
 (void)buf;(void)size;
 struct gbads_native_vfile *a=(struct gbads_native_vfile*)v;
 pthread_mutex_lock(&a->lock);
 if(!a->armed){pthread_mutex_unlock(&a->lock);return true;}
 if(!a->failed&&!gbads_native_save_error_pending()){
  size_t n=0;
  // Snapshot entire private VFile (not only active chip map); preserve
  // previous padded tail. All mGBA writes occur on this game thread.
  if(!gbads_fd_snapshot(a->tx.work,a->queued,&n,NULL)){
   a->failed=true;gbads_native_save_error();
  }else{
   if(!a->started)a->started=pthread_create(&a->thread,NULL,gbads_native_save_worker,a)==0;
   if(!a->started){a->failed=true;gbads_native_save_error();}
   else{a->queued_size=n;a->pending=true;pthread_cond_signal(&a->cond);}
  }
 }
 bool ok=!a->failed&&!gbads_native_save_error_pending();
 pthread_mutex_unlock(&a->lock);return ok;
}
static bool gbads_native_close(struct VFile *v){
 struct gbads_native_vfile *a=(struct gbads_native_vfile*)v;
 // Final snapshot catches writes after last periodic sync, but never
 // commits a failed/unarmed load. Core has unmapped, private memfd valid.
 bool ok=!a->armed||gbads_native_sync(v,NULL,0);
 if(a->started){pthread_mutex_lock(&a->lock);a->quit=true;
  pthread_cond_signal(&a->cond);pthread_mutex_unlock(&a->lock);
  pthread_join(a->thread,NULL);
 }
 const bool inner_ok=a->inner->close(a->inner);
 if(a->failed||!inner_ok){gbads_native_save_error();ok=false;}
 pthread_mutex_destroy(&a->lock);pthread_cond_destroy(&a->cond);
 gbads_tx_close(&a->tx);free(a);return ok;
}
static off_t gn_seek(struct VFile*v,off_t o,int w){struct VFile*i=((struct gbads_native_vfile*)v)->inner;return i->seek(i,o,w);}
static ssize_t gn_read(struct VFile*v,void*p,size_t n){struct VFile*i=((struct gbads_native_vfile*)v)->inner;return i->read(i,p,n);}
static ssize_t gn_readline(struct VFile*v,char*p,size_t n){struct VFile*i=((struct gbads_native_vfile*)v)->inner;return i->readline(i,p,n);}
static ssize_t gn_write(struct VFile*v,const void*p,size_t n){struct VFile*i=((struct gbads_native_vfile*)v)->inner;return i->write(i,p,n);}
static void* gn_map(struct VFile*v,size_t n,int f){struct VFile*i=((struct gbads_native_vfile*)v)->inner;return n<=GBADS_SAVE_MAX?i->map(i,n,f):NULL;}
static void gn_unmap(struct VFile*v,void*p,size_t n){struct VFile*i=((struct gbads_native_vfile*)v)->inner;i->unmap(i,p,n);}
static void gn_truncate(struct VFile*v,size_t n){
 struct VFile*i=((struct gbads_native_vfile*)v)->inner;
 if(n<=GBADS_SAVE_MAX)i->truncate(i,n);else gbads_native_save_error();
}
static ssize_t gn_size(struct VFile*v){struct VFile*i=((struct gbads_native_vfile*)v)->inner;return i->size(i);}
static inline struct VFile* gbads_native_save_open(const char *path){
 if(gbads_native_save_error_pending())return NULL;
 struct gbads_native_vfile *a=calloc(1,sizeof *a);if(!a)return NULL;
 if(!gbads_tx_open(&a->tx,path)){free(a);return NULL;}
 int fd=fcntl(a->tx.work,F_DUPFD_CLOEXEC,3);
 a->inner=fd>=0?VFileFromFD(fd):NULL;
 if(!a->inner){struct stat x,y;if(fd>=0&&!fstat(fd,&x)&&!fstat(a->tx.work,&y)&&x.st_dev==y.st_dev&&x.st_ino==y.st_ino)close(fd);gbads_tx_close(&a->tx);free(a);return NULL;}
 if(pthread_mutex_init(&a->lock,NULL)){a->inner->close(a->inner);gbads_tx_close(&a->tx);free(a);return NULL;}
 if(pthread_cond_init(&a->cond,NULL)){pthread_mutex_destroy(&a->lock);a->inner->close(a->inner);gbads_tx_close(&a->tx);free(a);return NULL;}
 a->d=(struct VFile){gbads_native_close,gn_seek,gn_read,gn_readline,gn_write,gn_map,gn_unmap,gn_truncate,gn_size,gbads_native_sync};
 return &a->d;
}
/* Only after actual GBA core accepted the VFile. No failed load may
 * publish its private mapped data when core->deinit closes it. */
static inline void gbads_native_save_arm(struct VFile *v){
 if(v)((struct gbads_native_vfile*)v)->armed=true;
}
#endif
