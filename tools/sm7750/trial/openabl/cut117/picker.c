// SPDX-License-Identifier: GPL-3.0-or-later
/* Link to an unmodified OpenABL source tree for host selection tests. */
#include <stdio.h>
#include <stdlib.h>
#include "Core/Bls.h"
int main(int argc,char **argv)
{
    if (argc!=3 && argc!=4) return 2;
    const UINTN count=argc-2;
    BOOT_ENTRY entries[2]={0};
    for (UINTN i=0;i<count;i++) {
        entries[i].Id=BlsSplitCounter(argv[i+2],".conf",&entries[i].HasCounter,
                                      &entries[i].Counter);
        if (!entries[i].Id) return 3;
    }
    UINTN pick=0;
    if (!BlsPickDefault(entries,count,argv[1],&pick) || pick>=count) return 4;
    BOOT_ENTRY *e=&entries[pick];
    puts(e->Id);
    if (e->HasCounter) {
        char *next=BlsCountedName(e->Id,BlsCounterBumped(e->Counter));
        if (!next) return 5;
        puts(next);
        free(next);
    }
    for (UINTN i=0;i<count;i++) free(entries[i].Id);
    return 0;
}
