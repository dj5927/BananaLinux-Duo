// SPDX-License-Identifier: GPL-3.0-or-later
#include <stdio.h>
#include <stdlib.h>
#include <assert.h>
#include "Core/Bls.h"
#include "Base/Memory.h"
static char *readfile(const char *name){
    static char text[8193];
    FILE *f=fopen(name,"rb");
    assert(f);
    size_t n=fread(text,1,sizeof text,f);
    assert(n>0 && n<sizeof text && !ferror(f));
    fclose(f);
    text[n]=0;
    return text;
}
int main(int argc,char **argv){
    BOOT_ENTRY entries[8]={0};
    assert(argc>=3 && argc<=10);
    UINTN count=argc-2,idx=0;
    CHAR8 *pattern=BlsLoaderConfDefault(TextOf(readfile(argv[1])));
    for(UINTN i=0;i<count;i++)
        assert(BlsType1Entry(argv[i+2],TextOf(readfile(argv[i+2])),BLS_ARCH,&entries[i]));
    BlsSort(entries,count);
    assert(BlsPickDefault(entries,count,pattern,&idx));
    BOOT_ENTRY *e=&entries[idx];
    char *next=e->HasCounter?BlsCountedName(e->Id,BlsCounterBumped(e->Counter)):NULL;
    printf("%s %s %u\n",e->Id,next?next:"-",BootEntryIsBad(e)?1:0);
    if(next)FreePool(next);
    if(pattern)FreePool(pattern);
    for(UINTN i=0;i<count;i++)BootEntryFree(&entries[i]);
}
