#include <poll.h>
#include <sys/ioctl.h>
#include <sound/asound.h>
#include <unistd.h>
#include <string.h>
#include <assert.h>
static int current, events, error;
static struct snd_ctl_elem_id id;
void simulate(int value, int count, int failure)
{
    current = value;
    events = count;
    error = failure;
}
static int request(int fd, unsigned long op, void *arg)
{
    assert(fd >= 0);
    if (op == SNDRV_CTL_IOCTL_SUBSCRIBE_EVENTS) return error == 1 ? -1 : 0;
    if (op == SNDRV_CTL_IOCTL_ELEM_INFO) {
        struct snd_ctl_elem_info *i = arg;
        i->id.numid = 42;
        id = i->id;
        i->type = SNDRV_CTL_ELEM_TYPE_BOOLEAN;
        i->count = 1;
        i->access = SNDRV_CTL_ELEM_ACCESS_READ;
        return 0;
    }
    assert(op == SNDRV_CTL_IOCTL_ELEM_READ);
    struct snd_ctl_elem_value *v = arg;
    v->id = id;
    v->value.integer.value[0] = current;
    return error == 2 ? -1 : 0;
}
static int ready(struct pollfd *p, nfds_t n, int wait)
{
    assert(n==1 && !wait);
    p->revents = events ? POLLIN : 0;
    return !!events;
}
static ssize_t take(int fd, void *data, size_t size)
{
    assert(fd >= 0 && events && size == sizeof(struct snd_ctl_event));
    struct snd_ctl_event *e = data;
    *e = (struct snd_ctl_event){0};
    e->data.elem.id = id;
    e->data.elem.mask = SNDRV_CTL_EVENT_MASK_VALUE;
    --events;
    return size;
}
#define ioctl request
#define poll ready
#define read take
#include "monitor.c"
