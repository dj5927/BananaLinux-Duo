/* SM7750 lab guard. Call under the update lock on authenticated slot
 * observations. Does not grant permission to write to an ESP or select media. */
#ifndef SM7750_TRIAL_H
#define SM7750_TRIAL_H
#include <stdint.h>
#include <stdio.h>
#include <string.h>

struct trial_identity {
    char candidate, previous;
    const char *version, *hash;
};
enum trial_action {
    HOLD, COUNT_START, WAIT_FOR_MENU, CONFIRM, RESTORE_NEXT, RESTORE_REBOOT
};
struct trial_observation {
    int identity_verified, fallback_verified, data_ready, data_failed, menu_ok;
    uint64_t data_wait, menu_wait;
};
static int trial_format(const struct trial_identity *id,unsigned starts,char out[160])
{
    if (!id || !id->version || !id->hash || starts>2 ||
        !((id->candidate=='a' && id->previous=='b') ||
          (id->candidate=='b' && id->previous=='a')) ||
        !id->version[0] || strlen(id->version)>64 ||
        strspn(id->version,"0123456789abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ._+-")!=strlen(id->version) ||
        strlen(id->hash)!=64 || strspn(id->hash,"0123456789abcdef")!=64) return 0;
    int n=snprintf(out,160,"%c %c %s %s %u\n",id->candidate,id->previous,
                   id->version,id->hash,starts);
    return n>0 && n<160 ? n : 0;
}

static int trial_parse(const struct trial_identity *id,const char *raw,size_t bytes)
{
    char expected[160];
    for (int i=0;i<=2;i++) {
        int n=trial_format(id,(unsigned)i,expected);
        if (n && bytes==(size_t)n && !memcmp(expected,raw,bytes)) return i;
    }
    return -1;
}

/* starts_before is the count before this boot. Save its increment before
 * entering the UI, then retain this snapshot for the current boot only. */
static enum trial_action trial_decide(int starts_before,int starting,
                                     const struct trial_observation *o)
{
    if (!o->identity_verified || starts_before<0 || starts_before>2) return HOLD;
    if (starting && !o->fallback_verified) return HOLD;
    if (starting && starts_before<2) return COUNT_START;
    if (o->menu_ok && !o->data_failed) {
        if (starting || !o->data_ready || starts_before==2) return HOLD;
        return CONFIRM;
    }
    if (starts_before<2 && o->data_wait<900 && o->menu_wait<180) return WAIT_FOR_MENU;
    if (!o->fallback_verified) return HOLD;
    return o->data_ready ? RESTORE_REBOOT : RESTORE_NEXT;
}
#endif
