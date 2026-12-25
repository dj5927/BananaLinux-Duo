#include "fps.h"
#include <cassert>
int main() {
    int visible=0;
    unsigned last=0;
    while(getchar()!=EOF) {
        bool changed=pirry_fps::poll(visible,last);
        printf("%d %u %d\n",int(changed),last,visible);
        fflush(stdout);
    }
}
