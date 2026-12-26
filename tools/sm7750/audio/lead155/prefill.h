// SPDX-License-Identifier: GPL-3.0-or-later
#pragma once
#include <array>
#include <cerrno>
#include <cstdint>

namespace banana {
template<class Write, class Wait, class Cancel, class Now>
bool prefillStereo(Write write, Wait wait, Cancel cancel, Now now) {
    std::array<int16_t,1920> pad{};
    const auto start=now();
    unsigned done=0;
    for(unsigned calls=0;calls<1024;++calls) {
        if(cancel() || now()-start>=20)return false;
        const long n=write(pad.data()+2*done,960-done);
        if(n>0) {
            if(n>long(960-done))return false;
            done+=unsigned(n);
            if(done==960)return true;
            continue;
        }
        if(n==-EINTR)continue;
        if(n!=0 && n!=-EAGAIN)return false;
        if(cancel())return false;
        int rc=wait(2);
        if(rc<0 && rc!=-EINTR && rc!=-EAGAIN)return false;
    }
    return false;
}
}
