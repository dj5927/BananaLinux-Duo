// SPDX-License-Identifier: MIT
#include "sm7750-game-lease-contract.h"
#include <cassert>
using namespace sm7750lease;
int main() {
    const Plane primary{22,1,11,44,true}, overlay{33,0,0,0,true};
    assert(exactRoster({10,11,22},10,11,{primary}));
    assert(exactRoster({33,10,22,11},10,11,{primary,overlay}));
    assert(!exactRoster({10,11,22,44},10,11,{primary}));
    assert(!exactRoster({10,11,22,22},10,11,{primary,overlay}));
    assert(!exactRoster({10,11,22},10,11,{{22,2,11,44,true}}));
    assert(!exactRoster({10,11,22},10,11,{{22,1,12,44,true}}));
    assert(!exactRoster({10,11,22},10,11,{{22,1,11,44,false}}));
    assert(!exactRoster({10,11,22},10,11,{{22,1,11,0,true}}));
    assert(!exactRoster({10,11,22,33},10,11,{primary,{33,0,12,55,true}}));
    assert(!exactRoster({10,11,22,33},10,11,{primary,{33,1,11,55,true}}));
    assert(!exactRoster({10,11,22},10,10,{primary}));
}
