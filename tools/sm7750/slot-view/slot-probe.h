/* Initial partition inspection must follow the same authenticated pin as
 * the bounded mapping, even when the other region has no readable header. */
#ifndef SM7750_SLOT_PROBE_H
#define SM7750_SLOT_PROBE_H
#include "slot-view.h"

static int region_mirror(int disk,int partition,uint64_t base,uint64_t offset,
                         unsigned char *buffer,size_t bytes)
{
    unsigned char mirror[512];
    return bytes<=sizeof(mirror) && base <= INT64_MAX-2*REGION_BYTES &&
           offset<=2*REGION_BYTES-bytes &&
           pread(disk,mirror,bytes,(off_t)(base+offset))==(ssize_t)bytes &&
           pread(partition,buffer,bytes,(off_t)offset)==(ssize_t)bytes &&
           !memcmp(buffer,mirror,bytes);
}

/* -1 means the mapping itself cannot be trusted. */
static int region_state(int disk,int partition,uint64_t base,uint64_t capacity,
                        const struct slot_pin *pin)
{
    struct loop_config cfg;
    unsigned char header[512],magic[8];
    if (!view_plan(partition,capacity,pin,&cfg) ||
        !region_mirror(disk,partition,base,cfg.info.lo_offset,header,sizeof(header)) ||
        !region_mirror(disk,partition,base,cfg.info.lo_offset+65536+64,magic,sizeof(magic)))
        return -1;
    if (!memcmp(magic,"_BHRfS_M",8)) return -1;
    uint32_t nodes,block;
    uint64_t used;
    memcpy(&nodes,header+4,sizeof(nodes));
    memcpy(&block,header+12,sizeof(block));
    memcpy(&used,header+40,sizeof(used));
    block=le32toh(block);
    used=le64toh(used);
    return !memcmp(header,"hsqs",4) && nodes && block>=4096 && block<=1048576 &&
           !(block&(block-1)) && !memcmp(header+28,"\004\000\000\000",4) &&
           used>=96 && used<=pin->bytes && pin->bytes-used<4096;
}
static inline int probe_region(int disk,int partition,uint64_t base,uint64_t capacity,
                               const struct slot_pin *pin)
{
    return region_state(disk,partition,base,capacity,pin)==1;
}
#endif
