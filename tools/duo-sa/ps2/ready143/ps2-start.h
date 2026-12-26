// SPDX-License-Identifier: MIT
#pragma once
#include "armsx2-owner-menu.h"
#include "sa-owner-controls.h"

namespace banana {
// Both bridges consume commands before admission, but issue no result.
// Do not start the pause handshake until this session accepts controls.
inline bool requestPs2Editor(Armsx2OwnerMenu& menu, bool opened, double now,
                             const std::string& path, uid_t owner) {
    if (!opened || menu.busy()) return false;
    owner_sa::Status current;
    if (!owner_sa::readStatus(path,current,owner) || current.phase!="running" ||
        current.caps!="BANANA_SA_CAPS_V1:quit,save,load,fast") return false;
    return menu.request(now);
}
}
