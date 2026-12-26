// SPDX-License-Identifier: GPL-3.0-or-later
// Exercise the actual lower-screen owner and client in a disposable process.
// No DRM device, ROM, launcher, live user environment or game is needed.
#define _GNU_SOURCE
#include "gbads-lower-client.h"
#include "gbads-lower-owner.h"
#include <assert.h>
#include <stdio.h>
#include <sys/wait.h>
int main(void){
    int high=0;
    for(int i=0;i<32;i++){
        struct gbads_lower_owner o={0};
        assert(gbads_owner_create(&o));
        high+=(o.generation>INT_MAX);
        pid_t child=fork();
        assert(child>=0);
        if(child==0){
            assert(gbads_owner_child_environment(&o));
            assert(gbads_parse_uint(getenv("BANANA_GBADS_LOWER_GENERATION"))==o.generation);
            assert(gbads_parse_uint(getenv("BANANA_GBADS_LOWER_FD"))==(uint32_t)o.fd);
            struct gbads_lower_client c={0};
            assert(gbads_client_attach(&c));
            assert(c.generation==o.generation);
            assert(!getenv("BANANA_GBADS_LOWER_GENERATION")&&!getenv("BANANA_GBADS_LOWER_FD"));
            gbads_client_close(&c);
            _exit(0);
        }
        int status;
        assert(waitpid(child,&status,0)==child && WIFEXITED(status) && WEXITSTATUS(status)==0);
        gbads_owner_close(&o);
    }
    printf("PASS 32 owner/child lower-screen transfers, %d above INT_MAX\n",high);
}
