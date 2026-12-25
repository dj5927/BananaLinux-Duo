// Host-only route and denial fixture. No game or hardware access.
#include "../..//ui/src/duo-owner-gpu-test.h"
#include <cassert>
int main() {
    using namespace banana::duo_owner_gpu_test;
    assert(classify("psp",psp)==Kind::Psp);
    assert(classify("ps2",ps2)==Kind::Ps2);
    assert(classify("saturn",pirry)==Kind::Pirry);
    assert(classify("dreamcast",flycast)==Kind::Flycast);
    assert(classify("dreamcast",pirry)==Kind::None);
    assert(classify("psp",flycast)==Kind::None);
    assert(classify("psp",ps2)==Kind::None);
    assert(classify("ps2",pirry)==Kind::None);
    assert(classify("saturn","/usr/libexec/banana/run-pirry-owner-test %ROM% ")==Kind::None);
    assert(classify("psp","/bin/sh /usr/libexec/banana/run-owner-ppsspp %ROM%")==Kind::None);
    assert(reserved(psp) && reserved(ps2) && reserved(pirry) && reserved(flycast));
    assert(!reserved("/usr/libexec/banana/run-retroarch %ROM%"));
    assert(!launcher(Kind::None) && !ready(Kind::None));
    // Host fixture is not an immutable owner-root image.
    assert(!ready(Kind::Psp) && !ready(Kind::Ps2) && !ready(Kind::Pirry) && !ready(Kind::Flycast));
}
