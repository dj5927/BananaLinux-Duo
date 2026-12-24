// Compile for target AArch64, run with exact target glibc and locale/gconv.
#include <locale.h>
#include <langinfo.h>
#include <stdlib.h>
#include <stdio.h>
#include <string.h>
#include <wchar.h>
#include <iconv.h>
int main(void) {
    // Follow the locale inherited by the emulator, not an explicit override.
    const char *locale=setlocale(LC_CTYPE,"");
    wchar_t wc=0;
    const char name[]="한";
    size_t decoded=mbrtowc(&wc,name,strlen(name),NULL);
    if (!locale || strcmp(nl_langinfo(CODESET),"UTF-8") || decoded!=3 || wc!=0xd55c) {
        fprintf(stderr,"Locale %s codeset %s MB_CUR_MAX=%zu decode=%zu\n",locale?locale:"NULL",nl_langinfo(CODESET),MB_CUR_MAX,decoded);
        return 1;
    }
    iconv_t cd=iconv_open("UTF-8","CP949");
    if (cd==(iconv_t)-1) return 2;
    char korean[]={ (char)0xc7,(char)0xd1 };
    char out[8]={0}, *src=korean,*dst=out;
    size_t n=2,m=sizeof out;
    size_t result=iconv(cd,&src,&n,&dst,&m);
    iconv_close(cd);
    if(result==(size_t)-1 || n || dst-out!=3 || memcmp(out,name,3)) return 3;
    puts("PASS ARM64 glibc Korean UTF-8 locale and CP949 conversion");
    return 0;
}
