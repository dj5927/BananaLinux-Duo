/* SPDX-License-Identifier: MIT */
#include "duo_menu_cues.h"
#include <assert.h>
#include <stdio.h>
int main(void)
{
    struct duo_cues q={0};
    static const int16_t a[2400]={1}, b[2400]={2}, c[2400]={3};
    const int16_t* p=0;
    duo_cues_push(&q,a,1200,0);
    assert(duo_cues_next(&q,0,&p)==960 && p==a);
    duo_cues_accepted(&q,200); // partial write
    duo_cues_push(&q,a,1200,5); // duplicate
    duo_cues_push(&q,b,1200,20);
    duo_cues_push(&q,c,1200,30); // latest wins, no mixing
    assert(duo_cues_next(&q,31,&p)==960 && p==a+400);
    duo_cues_accepted(&q,960);
    assert(duo_cues_next(&q,32,&p)==40 && p==a+2320);
    duo_cues_accepted(&q,40);
    assert(duo_cues_next(&q,33,&p)==960 && p==c);
    duo_cues_accepted(&q,960);
    duo_cues_push(&q,b,1200,34);
    duo_cues_accepted(&q,240);
    assert(!duo_cues_next(&q,200,&p)); // stale pending dropped
    duo_cues_reset(&q);
    assert(!duo_cues_next(&q,200,&p));
    duo_cues_push(&q,a,48001,200); // bounded length
    assert(!duo_cues_next(&q,200,&p));
    puts("PASS partial block, one voice, duplicate/latest/expiry and ownership reset");
}
