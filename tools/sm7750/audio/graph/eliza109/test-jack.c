#include <assert.h>
#include <fcntl.h>
#include <string.h>
#include <sys/ioctl.h>
#include <unistd.h>
#include <sound/asound.h>
static int fault, state, calls;
static int simulate(int fd, unsigned long op, void *arg)
{
    assert(fd >= 0);
    ++calls;
    if (op == SNDRV_CTL_IOCTL_ELEM_INFO) {
        struct snd_ctl_elem_info *info = arg;
        assert(!strcmp((char *)info->id.name,"Headphone Jack"));
        info->id.numid = 41;
        info->type = SNDRV_CTL_ELEM_TYPE_BOOLEAN;
        info->count = 1;
        info->access = SNDRV_CTL_ELEM_ACCESS_READ;
        switch (fault) {
        case 1: return -1;
        case 2: info->type = SNDRV_CTL_ELEM_TYPE_INTEGER; break;
        case 3: info->count = 2; break;
        case 4: info->access |= SNDRV_CTL_ELEM_ACCESS_INACTIVE; break;
        case 5: info->access = 0; break;
        case 6: info->id.index++; break;
        case 7: info->id.iface = SNDRV_CTL_ELEM_IFACE_MIXER; break;
        case 8: info->id.name[0] = 'X'; break;
        }
        return 0;
    }
    assert(op == SNDRV_CTL_IOCTL_ELEM_READ);
    struct snd_ctl_elem_value *val = arg;
    assert(val->id.numid == 41);
    if (fault == 9) return -1;
    if (fault == 10) val->id.numid++;
    if (fault == 11) val->id.device++;
    val->value.integer.value[0] = state;
    return 0;
}
#define ioctl simulate
#include "jack.c"
int main(void)
{
    int fd = open("/dev/null",O_RDONLY);
    assert(fd >= 0);
    for (state = -1; state <= 2; ++state)
        assert(eliza_jack(fd) == ((state==0 || state==1) ? state : -1));
    state = 0;
    for (fault=1; fault<=11; ++fault)
        assert(eliza_jack(fd)==-1);
    close(fd);
    fd=open("/dev/null",O_RDWR);
    calls=0;
    assert(fd>=0 && eliza_jack(fd)==-1 && calls==0);
    close(fd);
    return 0;
}
