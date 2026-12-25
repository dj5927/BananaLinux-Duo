/* Lab only. Both pins and their order must be authorized for the same
 * board, carrier and release policy by the caller. No discovery by scan. */
#ifndef SM7750_FALLBACK_H
#define SM7750_FALLBACK_H
#include "mount-view.h"
#include "slot-probe.h"

struct slot_choices {
    const struct slot_pin *preferred, *recovery;
    int first_ok, second_ok;
};

static int inspect_choices(int disk,int p3,uint64_t base,uint64_t capacity,
                           const struct slot_pin *first,const struct slot_pin *second,
                           struct slot_choices *out)
{
    *out=(struct slot_choices){0};
    struct loop_config cfg;
    if (!first || !second || first->slot==second->slot ||
        !view_plan(p3,capacity,first,&cfg) || !view_plan(p3,capacity,second,&cfg))
        return 0;
    int a=region_state(disk,p3,base,capacity,first);
    if (a<0) return 0;
    int b=region_state(disk,p3,base,capacity,second);
    if (!a && b!=1) return 0;
    *out=(struct slot_choices){first,second,a==1,b==1};
    return 1;
}

static const char *mount_choices(int p3,const struct slot_choices *choices,
                                 const char *root,int (*same)(int,void *),
                                 void *ctx,char *selected)
{
    *selected=0;
    if (!choices->preferred || !choices->recovery ||
        choices->preferred->slot==choices->recovery->slot) return "pins";
    if (choices->first_ok) {
        const char *why=mount_slot(p3,choices->preferred,root,same,ctx);
        if (!why) {
            *selected=choices->preferred->slot;
            return NULL;
        }
        /* Never retry a media, mapping, mount or cleanup failure. */
        if (strcmp(why,"digest") || !choices->second_ok) return why;
    }
    if (!choices->second_ok) return "no-root";
    const char *why=mount_slot(p3,choices->recovery,root,same,ctx);
    if (!why) *selected=choices->recovery->slot;
    return why;
}
#endif
