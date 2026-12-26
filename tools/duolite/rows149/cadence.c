// SPDX-License-Identifier: GPL-3.0-or-later
// Virtual clock, one producer attempt per refresh. No DRM or core timing measured.
#include <assert.h>
#include <stdio.h>
#include "fbneo-dual-transport.h"
static struct fbneo_dual_transport t;
static int simulate(int phase,int work,int attempt){
    const int period=16667;
    uint32_t pixels[128]={0};
    struct duo_fbneo_frame f={(uint8_t*)pixels,32,sizeof pixels,8,16,4,1,2},out;
    assert(fbneo_dual_init(&t,1));
    fbneo_dual_store(&t.paused,0);
    int ack=-1;
    unsigned seq=0;
    for(int i=0;i<60;i++){
        int now=i*period+attempt;
        if(ack>=0 && ack<=now){
            assert(fbneo_dual_displayed(&t,1,seq,1));
            ack=-1;
        }
        if(!fbneo_dual_can_reserve(&t,1,1))continue;
        assert(ack<0);
        struct fbneo_dual_slot *s=fbneo_dual_reserve(&t,1,++seq,1,&f);
        assert(s && fbneo_dual_commit(&t,1,s,seq,1));
        // Upper flip occurs at next tick. Lower only gets READY at that event.
        int top=(i+1)*period;
        assert(fbneo_dual_take(&t,1,seq-1,1,&out)==s);
        fbneo_dual_release(s);
        ack=top+phase;
        while(ack<top+work)ack+=period;
    }
    printf("phase=%d work=%d attempt=%d accepted=%u/60\n",phase,work,attempt,seq);
    return seq;
}
int main(void){
    assert(simulate(8000,3000,12000)==60);
    assert(simulate(8000,3000,2000)==30);
    assert(simulate(2000,3000,12000)==30);
}
