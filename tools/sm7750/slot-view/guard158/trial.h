// SPDX-License-Identifier: MIT
#ifndef SM_TRIAL_158
#define SM_TRIAL_158
#include <fcntl.h>
#include <string.h>
#include <sys/stat.h>
#include <unistd.h>

#define BLI158 "-4a67b082-0a4c-41cf-b6c7-440b29bb8c4f"
#define SELECT158 "LoaderEntrySelected" BLI158
#define PATH158 "LoaderBootCountPath" BLI158
#define ENTRY158 "banana-trial158-b.conf"
#define COUNT158 "\\loader\\entries\\banana-trial158-b+0-1.conf"

static int match158(int dir,const char *key,const char *expected)
{
    unsigned char raw[256],extra;
    struct stat st;
    size_t len=strlen(expected);
    if(len>(sizeof raw-6)/2)return 0;
    size_t size=6+2*len;
    int fd=openat(dir,key,O_RDONLY|O_NONBLOCK|O_NOFOLLOW|O_CLOEXEC);
    if(fd<0)return 0;
    int ok=!fstat(fd,&st) && S_ISREG(st.st_mode) && st.st_nlink==1 &&
        st.st_size==(off_t)size && read(fd,raw,sizeof raw)==(ssize_t)size &&
        read(fd,&extra,1)==0;
    if(close(fd) || !ok)return 0;
    /* OpenABL Bli.c: volatile BS|RT, exact UTF-16LE including terminator. */
    if(raw[0]!=6 || raw[1] || raw[2] || raw[3])return 0;
    for(size_t i=0;i<=len;i++)
        if(raw[4+2*i]!=(unsigned char)expected[i] || raw[5+2*i])return 0;
    return 1;
}
static int trial158(int dir)
{
    return match158(dir,SELECT158,ENTRY158) && match158(dir,PATH158,COUNT158);
}
static void restrict158(int counted,int *first_ok)
{
    if(!counted)*first_ok=0;
}
#endif
