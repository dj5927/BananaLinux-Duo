/* No game, BIOS or ROM. Actual pinned libmgba raw save mappings via the
 * exact extracted GBADS async VFile facade. Tests only scratch files. */
#define _GNU_SOURCE
#include <assert.h>
#include <stdio.h>
#include <stdint.h>
#include <string.h>
#include <stdlib.h>
#include <stdbool.h>
#include <fcntl.h>
#include <pthread.h>
#include <sys/stat.h>
#include <unistd.h>
#include <mgba/core/core.h>
#include <mgba/gba/core.h>
#include <mgba/internal/gba/gba.h>
#include <mgba-util/vfs.h>
#include "gbads-native-transaction-vfile.h"
static void prepare(const char* path,size_t len){
    int fd=open(path,O_WRONLY|O_CREAT|O_EXCL,0600);assert(fd>=0);
    unsigned char b[4096];memset(b,0xE7,sizeof b);
    for(size_t at=0;at<len;at+=sizeof b){
        size_t n=len-at<sizeof b?len-at:sizeof b;
        assert(write(fd,b,n)==(ssize_t)n);
    }
    assert(!close(fd));
}
static void prove(const char* file,enum GBASavedataType type,size_t active,bool padded){
    size_t total=padded?131072:active;
    if(padded)prepare(file,total);else assert(access(file,F_OK)<0);
    struct mCore* core=GBACoreCreate();assert(core&&core->init(core));
    struct VFile* vf=gbads_native_save_open(file);assert(vf&&core->loadSave(core,vf));gbads_native_save_arm(vf);
    struct GBASavedata* save=&((struct GBA*)core->board)->memory.savedata;
    GBASavedataForceType(save,type);
    assert(save->data&&GBASavedataSize(save)==active);
    assert(save->data[0]==(padded?0xE7:0xFF));
    save->data[0]=0x34;save->data[active-1]=0x82;
    assert(vf->sync(vf,save->data,active));
    // Exact native close path joins any queued async save worker.
    core->deinit(core);assert(!gbads_native_save_error_pending());
    int fd=open(file,O_RDONLY);assert(fd>=0);
    struct stat st;assert(!fstat(fd,&st)&&st.st_size==(off_t)total);
    unsigned char b;
    assert(pread(fd,&b,1,0)==1&&b==0x34);
    assert(pread(fd,&b,1,active-1)==1&&b==0x82);
    if(total>active){
        assert(pread(fd,&b,1,active)==1&&b==0xE7);
        assert(pread(fd,&b,1,total-1)==1&&b==0xE7);
    }
    close(fd);
    // Reload same bytes without a ROM and verify the actual VFile mapping.
    core=GBACoreCreate();assert(core&&core->init(core));
    vf=gbads_native_save_open(file);assert(vf&&core->loadSave(core,vf));gbads_native_save_arm(vf);
    save=&((struct GBA*)core->board)->memory.savedata;
    GBASavedataForceType(save,type);
    assert(save->data&&save->data[0]==0x34&&save->data[active-1]==0x82);
    core->deinit(core);
    assert(!unlink(file));
}
int main(void){
    static const struct {enum GBASavedataType t;size_t n;} cases[]={
        {GBA_SAVEDATA_EEPROM512,512},{GBA_SAVEDATA_EEPROM,8192},
        {GBA_SAVEDATA_SRAM,32768},{GBA_SAVEDATA_SRAM512,65536},
        {GBA_SAVEDATA_FLASH512,65536},{GBA_SAVEDATA_FLASH1M,131072}
    };
    for(unsigned i=0;i<sizeof cases/sizeof cases[0];i++){
        char cwd[PATH_MAX],path[PATH_MAX];assert(getcwd(cwd,sizeof cwd));
        assert(snprintf(path,sizeof path,"%s/native-new.srm",cwd)<sizeof path);
        prove(path,cases[i].t,cases[i].n,false);
        assert(snprintf(path,sizeof path,"%s/native-padded.srm",cwd)<sizeof path);
        prove(path,cases[i].t,cases[i].n,true);
    }
    puts("PASS native libmgba VFile six types: 12 new/padded close/reload fixtures; no ROM");
}
