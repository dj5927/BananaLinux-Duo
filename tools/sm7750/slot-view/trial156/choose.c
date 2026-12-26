// SPDX-License-Identifier: MIT
// Read-only simulation of the pinned root check. No loop or device access.
#define _GNU_SOURCE
#include <assert.h>
#include <stdio.h>
#include "slot-view.h"
#include "lab-pins.h"
#define SM7750_MOUNT_VIEW_H
static const char *mount_slot(int fd,const struct slot_pin *pin,const char *root,
                             int (*same)(int,void *),void *ctx) {
    (void)root;(void)same;(void)ctx;
    return check_view_bytes(fd,pin->slot=='A'?0:REGION_BYTES,pin)?NULL:"digest";
}
#include "fallback.h"
int main(void) {
    int fd=open("test.p3",O_RDONLY|O_NOFOLLOW|O_CLOEXEC);
    struct stat st;
    assert(fd>=0 && !fstat(fd,&st) && S_ISREG(st.st_mode) && st.st_size==2*REGION_BYTES);
    struct slot_choices choices;
    char selected=0;
    if(inspect_choices(fd,fd,0,2*REGION_BYTES,&lab_pin,&backup_pin,&choices)){
        const char *err=mount_choices(fd,&choices,NULL,NULL,NULL,&selected);
        assert((err==NULL)==(selected!=0));
    }
    close(fd);
    puts(selected=='A'?"A":selected=='B'?"B":"STOP");
}
