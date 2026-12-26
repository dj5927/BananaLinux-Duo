// Offline only. Read full slot payloads from files. No block devices or mounts.
#define _GNU_SOURCE
#include <assert.h>
#include <stdio.h>
#include "slot-view.h"
#include "lab-pins.h"
#define SM7750_MOUNT_VIEW_H
static int valid[2], calls;
static const char *mount_slot(int fd,const struct slot_pin *pin,const char *root,
                              int (*same)(int,void *),void *ctx) {
    (void)fd;(void)root;(void)same;(void)ctx;
    ++calls;
    return valid[pin->slot-'A'] ? NULL : "digest";
}
#include "fallback.h"
static int load(const char *path) {
    int fd=open(path,O_RDONLY|O_CLOEXEC);
    struct stat st;
    assert(fd>=0 && !fstat(fd,&st) && S_ISREG(st.st_mode));
    return fd;
}
static void select_slot(int a,int b,char expected) {
    struct slot_choices options={&lab_pin,&backup_pin,1,1};
    valid[0]=a;valid[1]=b;calls=0;
    char slot='?';
    const char *error=mount_choices(-1,&options,NULL,NULL,NULL,&slot);
    assert(slot==expected && calls==(expected==lab_pin.slot?1:2));
    if(expected)assert(!error);else assert(error && !strcmp(error,"digest"));
}
int main(int argc,char **argv) {
    assert(argc==4);
    const struct slot_pin *a=lab_pin.slot=='A'?&lab_pin:&backup_pin;
    const struct slot_pin *b=lab_pin.slot=='B'?&lab_pin:&backup_pin;
    int current=load(argv[1]),recovery=load(argv[2]),different=load(argv[3]);
    int good_a=check_view_bytes(current,0,a),good_b=check_view_bytes(recovery,0,b);
    int other_a=check_view_bytes(different,0,a),other_b=check_view_bytes(current,0,b);
    assert(good_a && good_b && !other_a && !other_b);
    select_slot(good_a,good_b,lab_pin.slot);
    select_slot(other_a,good_b,'B');
    select_slot(good_a,other_b,'A');
    select_slot(other_a,other_b,0);
    select_slot(good_a,good_b,lab_pin.slot);
    printf("PASS primary %c, other release refused, fallback both ways, double mismatch stopped, restored\n",lab_pin.slot);
}
