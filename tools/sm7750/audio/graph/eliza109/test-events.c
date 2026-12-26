#include <assert.h>
#include <fcntl.h>
#include <string.h>
#include <unistd.h>
#include <sys/ioctl.h>
#include <sound/asound.h>
static int subscriptions;
static int simulate(int fd, unsigned long op, void *ptr)
{
    assert(fd >= 0 && op == SNDRV_CTL_IOCTL_SUBSCRIBE_EVENTS);
    assert(*(int *)ptr == 1);
    subscriptions++;
    return 0;
}
#define ioctl simulate
#include "jack.c"

int main(void)
{
    int p[2];
    assert(pipe(p) == 0);
    assert(eliza_subscribe(p[0]) == -1);
    assert(fcntl(p[0], F_SETFL, O_NONBLOCK) == 0);
    assert(fcntl(p[1], F_SETFL, O_NONBLOCK) == 0);
    assert(eliza_subscribe(p[1]) == -1);
    assert(eliza_subscribe(p[0]) == 0 && subscriptions == 1);
    assert(eliza_changes(p[0]) == 0);
    struct snd_ctl_event e = { .type = SNDRV_CTL_EVENT_ELEM };
    e.data.elem.mask = SNDRV_CTL_EVENT_MASK_VALUE;
    memcpy(e.data.elem.id.name,"Other",6);
    assert(write(p[1],&e,sizeof(e)) == sizeof(e));
    assert(eliza_changes(p[0]) == 0);
    memcpy(e.data.elem.id.name,jack_name,sizeof(jack_name));
    assert(write(p[1],&e,sizeof(e)) == sizeof(e));
    assert(eliza_changes(p[0]) == 1);
    e.data.elem.id.name[0] = 'X';
    e.data.elem.mask = SNDRV_CTL_EVENT_MASK_REMOVE;
    assert(write(p[1],&e,sizeof(e)) == sizeof(e));
    assert(eliza_changes(p[0]) == 1);
    e.data.elem.mask = SNDRV_CTL_EVENT_MASK_ADD;
    assert(write(p[1],&e,sizeof(e)) == sizeof(e));
    assert(eliza_changes(p[0]) == 1);
    e.data.elem.mask = SNDRV_CTL_EVENT_MASK_VALUE;
    for (int i=0;i<64;i++) assert(write(p[1],&e,sizeof(e)) == sizeof(e));
    assert(eliza_changes(p[0]) == -1);
    assert(write(p[1],&e,1) == 1 && eliza_changes(p[0]) == -1);
    close(p[1]);
    assert(eliza_changes(p[0]) == -1);
    close(p[0]);
    return 0;
}
