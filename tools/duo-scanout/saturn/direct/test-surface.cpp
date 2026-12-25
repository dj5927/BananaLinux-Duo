// SPDX-License-Identifier: GPL-2.0-or-later
#include "lite-surface.h"
#include <cstdio>
int main() {
    const char *flags[] = {nullptr, "", "0", "1", "10", "on"};
    int cases = 0;
    for (int resolution = -1; resolution <= 5; ++resolution)
        for (int owner = 0; owner < 6; ++owner)
            for (int half = 0; half < 6; ++half) {
                if (liteNativeSurface(resolution, flags[owner], flags[half]) !=
                    (resolution == 3 && owner == 3 && half == 3))
                    return 1;
                ++cases;
            }
    std::printf("PASS %d Saturn surface selections\n", cases);
}
