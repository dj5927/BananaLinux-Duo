// SPDX-License-Identifier: GPL-2.0-or-later
#pragma once
#include <SDL2/SDL.h>
#include <cstdio>
#include <cstring>

// Discover one physical joystick instead of using Lite's hardcoded GUID.
inline int probe_pad() {
    if (SDL_Init(SDL_INIT_JOYSTICK)!=0) return 69;
    int rc=69;
    if (SDL_NumJoysticks()==1 && !SDL_JoystickIsVirtual(0)) {
        auto *pad=SDL_JoystickOpen(0);
        if (pad) {
            const char *name=SDL_JoystickName(pad);
            char guid[33]{};
            SDL_JoystickGetGUIDString(SDL_JoystickGetGUID(pad),guid,sizeof guid);
            if (name && *name && strlen(name)<=128 && !strpbrk(name,"\t\n\r") &&
                SDL_JoystickNumButtons(pad)>=17 && SDL_JoystickGetAttached(pad)) {
                printf("%s\t%s\n",guid,name);
                rc=0;
            }
            SDL_JoystickClose(pad);
        }
    }
    SDL_Quit();
    return rc;
}
