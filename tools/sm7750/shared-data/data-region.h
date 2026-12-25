/* Only for the fixed 2 GiB external p4 experiment. The trusted 12-sector
 * reference must come from a checked, clean image, never the running card. */
#ifndef SM_DATA_REGION_H
#define SM_DATA_REGION_H
#include <stdint.h>
#include <string.h>
#include <unistd.h>
#define DATA_BASE (UINT64_C(7319552)*512)
#define DATA_SIZE (UINT64_C(4194304)*512)
#define REGION_SIZE (12*512)
static int data_regions(int disk,int part,const unsigned char *reference)
{
    unsigned char actual[2*REGION_SIZE],mirror[2*REGION_SIZE];
    if (pread(part,actual,sizeof(actual),0)!=(ssize_t)sizeof(actual) ||
        pread(disk,mirror,sizeof(mirror),DATA_BASE)!=(ssize_t)sizeof(mirror) ||
        memcmp(actual,mirror,sizeof(actual))) return 0;
    /* PercentInUse may change independently. Dirty/failed flags must be
     * clear. Neither a damaged backup nor an unexpected volume is repaired. */
    for (unsigned i=0;i<2;i++) {
        unsigned char *b=actual+i*REGION_SIZE;
        if (b[106] || b[107] || (b[112]>100 && b[112]!=255)) return 0;
        b[112]=reference[112];
        if (memcmp(b,reference,REGION_SIZE)) return 0;
    }
    return 1;
}
#endif
