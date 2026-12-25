// SPDX-License-Identifier: GPL-3.0-or-later
/* Link to an unmodified OpenABL source tree for host selection tests. */
#include <stdio.h>
#include <stdlib.h>
#include "Core/Bls.h"
int main(int argc,char **argv)
{
    if (argc!=4) return 2;
    BOOT_ENTRY entries[2]={0};
    for (int i=0;i<2;i++) {
        entries[i].Id=BlsSplitCounter(argv[i+2],".conf",&entries[i].HasCounter,
                                      &entries[i].Counter);
        if (!entries[i].Id) return 3;
    }
    UINTN pick=0;
    if (!BlsPickDefault(entries,2,argv[1],&pick) || pick>1) return 4;
    BOOT_ENTRY *e=&entries[pick];
    puts(e->Id);
    if (e->HasCounter) {
        char *next=BlsCountedName(e->Id,BlsCounterBumped(e->Counter));
        if (!next) return 5;
        puts(next);
        free(next);
    }
    free(entries[0].Id);
    free(entries[1].Id);
    return 0;
}
