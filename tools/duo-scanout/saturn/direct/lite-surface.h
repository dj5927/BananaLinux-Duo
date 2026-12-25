// SPDX-License-Identifier: GPL-2.0-or-later
#pragma once
#include <cstring>

inline bool liteNativeSurface(int resolution, const char* owner, const char* half)
{
    return resolution == 3 && owner && std::strcmp(owner, "1") == 0 &&
           half && std::strcmp(half, "1") == 0;
}
