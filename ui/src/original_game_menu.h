#pragma once
#include "kms.h"
#include "soft.h"
#include "input.h"
#include <csignal>
#include <sys/types.h>
#include <string>
namespace banana {
// Reuses BananaOS/BananaFront's original menu.c. No alternate UI layout.
#if defined(BANANA_DUO_GAME_MENU)
bool originalGameMenu(Display& display, SoftBackend& backend, Input& input,
                      pid_t game, int commands, int replies,
                      const std::string& rom, const volatile sig_atomic_t* stop, int childFd, bool advancedAllowed, bool statesAllowed = true);
#else
inline bool originalGameMenu(Display&, SoftBackend&, Input&, pid_t, int, int,
                             const std::string&, const volatile sig_atomic_t*, int, bool, bool = true) { return false; }
#endif
}
