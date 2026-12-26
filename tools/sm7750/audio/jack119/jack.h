#pragma once
#include <poll.h>
#include <sound/asound.h>
#include <string.h>
#include <sys/ioctl.h>
#include <unistd.h>

/* Dedicated, prevalidated, read-only ELIZA control descriptor.
 * A route is advice for the broker, never an instruction to open a device. */
enum output { MUTED = -1, SPEAKER = 0, HEADPHONES = 1 };
struct jack {
    int fd;
    unsigned numid;
    int pending, current;
};
static int jack_start(struct jack *j, int fd)
{
    *j = (struct jack){fd, 0, MUTED, MUTED};
    int on = 1;
    if (ioctl(fd, SNDRV_CTL_IOCTL_SUBSCRIBE_EVENTS, &on) != 0) return -1;
    struct snd_ctl_elem_info info = {0};
    info.id.iface = SNDRV_CTL_ELEM_IFACE_CARD;
    strcpy((char *)info.id.name, "Headphone Jack");
    if (ioctl(fd, SNDRV_CTL_IOCTL_ELEM_INFO, &info) != 0 ||
        !info.id.numid || info.id.iface != SNDRV_CTL_ELEM_IFACE_CARD ||
        info.id.index || info.id.device || info.id.subdevice ||
        strncmp((char *)info.id.name, "Headphone Jack", sizeof info.id.name) ||
        info.type != SNDRV_CTL_ELEM_TYPE_BOOLEAN || info.count != 1 ||
        !(info.access & SNDRV_CTL_ELEM_ACCESS_READ) ||
        (info.access & SNDRV_CTL_ELEM_ACCESS_INACTIVE)) return -1;
    j->numid = info.id.numid;
    return 0;
}

/* Call on POLLIN or a 25 ms timer. Invalidate on errors and topology
 * changes. Caller must close and redo card discovery if numid is zero. */
static int jack_step(struct jack *j)
{
    struct pollfd p = {j->fd, POLLIN, 0};
    if (!j->numid) goto fail;
    for (int i = 0;; ++i) {
        int n = poll(&p, 1, 0);
        if (!n) break;
        if (n < 0 || p.revents != POLLIN || i >= 64) goto fail;
        struct snd_ctl_event e;
        if (read(j->fd, &e, sizeof e) != sizeof e ||
            e.type != SNDRV_CTL_EVENT_ELEM ||
            (e.data.elem.mask & ~SNDRV_CTL_EVENT_MASK_VALUE)) goto fail;
        if (e.data.elem.id.numid == j->numid)
            j->current = j->pending = MUTED;
    }
    struct snd_ctl_elem_value v = {0};
    v.id.numid = j->numid;
    if (ioctl(j->fd, SNDRV_CTL_IOCTL_ELEM_READ, &v) ||
        v.id.numid != j->numid || v.id.iface != SNDRV_CTL_ELEM_IFACE_CARD ||
        v.id.index || v.id.device || v.id.subdevice ||
        strncmp((char *)v.id.name, "Headphone Jack", sizeof v.id.name)) goto fail;
    int race = poll(&p, 1, 0);
    if (race < 0 || (race && p.revents != POLLIN)) goto fail;
    if (race) return j->current = j->pending = MUTED;
    long state = v.value.integer.value[0];
    if (state != 0 && state != 1) goto fail;
    j->current = j->pending == state ? (int)state : MUTED;
    j->pending = (int)state;
    return j->current;
fail:
    j->numid = 0;
    return j->current = j->pending = MUTED;
}
