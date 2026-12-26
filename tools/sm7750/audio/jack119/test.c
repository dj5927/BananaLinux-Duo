#include <assert.h>
#include <stdio.h>
#include <poll.h>
#include <sys/ioctl.h>
#include <unistd.h>
#include <sound/asound.h>
#include <string.h>
static int state, events, mask, fail, race, unrelated;
static struct snd_ctl_elem_id id;
static int ctl(int fd, unsigned long op, void *data)
{
    assert(fd == 7);
    if (op == SNDRV_CTL_IOCTL_SUBSCRIBE_EVENTS) {
        assert(*(int *)data == 1);
        return fail == 1 ? -1 : 0;
    }
    if (op == SNDRV_CTL_IOCTL_ELEM_INFO) {
        struct snd_ctl_elem_info *i = data;
        assert(i->id.iface == SNDRV_CTL_ELEM_IFACE_CARD);
        assert(!strcmp((char *)i->id.name, "Headphone Jack"));
        i->id.numid = 42;
        id = i->id;
        i->type = SNDRV_CTL_ELEM_TYPE_BOOLEAN;
        i->count = fail == 2 ? 2 : 1;
        i->access = SNDRV_CTL_ELEM_ACCESS_READ;
        if (fail == 3) i->access |= SNDRV_CTL_ELEM_ACCESS_INACTIVE;
        return 0;
    }
    assert(op == SNDRV_CTL_IOCTL_ELEM_READ);
    struct snd_ctl_elem_value *v = data;
    assert(v->id.numid == 42);
    v->id = id;
    if (fail == 4) v->id.index++;
    v->value.integer.value[0] = state;
    if (race) events++;
    return fail == 5 ? -1 : 0;
}
static int ready(struct pollfd *p, nfds_t count, int timeout)
{
    assert(count == 1 && !timeout && p->fd == 7);
    p->revents = fail == 6 ? POLLHUP : events ? POLLIN : 0;
    return !!p->revents;
}
static ssize_t take(int fd, void *out, size_t size)
{
    assert(fd == 7 && events && size == sizeof(struct snd_ctl_event));
    struct snd_ctl_event *e = out;
    *e = (struct snd_ctl_event){0};
    e->data.elem.id.numid = unrelated ? 12 : 42;
    e->data.elem.mask = mask;
    events--;
    return fail == 7 ? 0 : (ssize_t)size;
}
#define ioctl ctl
#define poll ready
#define read take
#include "jack.h"
int main(void)
{
    struct jack j;
    mask = SNDRV_CTL_EVENT_MASK_VALUE;
    assert(!jack_start(&j, 7));
    assert(jack_step(&j) == MUTED && jack_step(&j) == SPEAKER);
    for (int k = 0; k < 1000; ++k) {
        events = 1;
        state ^= 1;
        assert(jack_step(&j) == MUTED && jack_step(&j) == state);
        unrelated = events = 1;
        assert(jack_step(&j) == state);
        unrelated = 0;
    }
    race = 1;
    assert(jack_step(&j) == MUTED && j.numid);
    race = 0;
    assert(jack_step(&j) == MUTED && jack_step(&j) == SPEAKER);
    state = 1;
    assert(jack_step(&j) == MUTED && jack_step(&j) == HEADPHONES);
    state = 2;
    assert(jack_step(&j) == MUTED && !j.numid);
    state = 0;
    for (fail = 1; fail <= 7; ++fail) {
        events = fail == 7;
        assert((jack_start(&j, 7) != 0) == (fail <= 3));
        assert(jack_step(&j) == MUTED && !j.numid);
    }
    fail = 0;
    events = 65;
    assert(!jack_start(&j, 7) && jack_step(&j) == MUTED && !j.numid);
    mask = SNDRV_CTL_EVENT_MASK_REMOVE;
    events = 1;
    assert(!jack_start(&j, 7) && jack_step(&j) == MUTED && !j.numid);
    puts("PASS 1000 jack changes, concurrent events, disconnect and invalid controls");
}
