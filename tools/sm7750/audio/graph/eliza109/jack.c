/* Read the ELIZA card jack only. The supervisor owns the verified descriptor. */
#include <fcntl.h>
#include <string.h>
#include <sys/ioctl.h>
#include <sound/asound.h>

static const char jack_name[] = "Headphone Jack";

static int matches(const struct snd_ctl_elem_id *id)
{
    return id->numid && id->iface == SNDRV_CTL_ELEM_IFACE_CARD &&
           !id->index && !id->device && !id->subdevice &&
           !memcmp(id->name, jack_name, sizeof(jack_name));
}

int eliza_jack(int fd)
{
    int flags = fcntl(fd, F_GETFL);
    if (flags < 0 || (flags & O_ACCMODE) != O_RDONLY)
        return -1;
    struct snd_ctl_elem_info info = {0};
    info.id.iface = SNDRV_CTL_ELEM_IFACE_CARD;
    memcpy(info.id.name, jack_name, sizeof(jack_name));
    if (ioctl(fd, SNDRV_CTL_IOCTL_ELEM_INFO, &info) < 0 ||
        !matches(&info.id) || info.type != SNDRV_CTL_ELEM_TYPE_BOOLEAN ||
        info.count != 1 || !(info.access & SNDRV_CTL_ELEM_ACCESS_READ) ||
        (info.access & SNDRV_CTL_ELEM_ACCESS_INACTIVE))
        return -1;
    struct snd_ctl_elem_value val = {0};
    val.id = info.id;
    if (ioctl(fd, SNDRV_CTL_IOCTL_ELEM_READ, &val) < 0 ||
        !matches(&val.id) || val.id.numid != info.id.numid)
        return -1;
    long state = val.value.integer.value[0];
    return state == 0 || state == 1 ? (int)state : -1;
}
