// SPDX-License-Identifier: GPL-2.0-or-later
inline bool allowed() {
    struct stat s{};
    const char *model=getenv("BANANA_BOARD");
    if (!model || geteuid()!=1000 || lstat("/etc/banana/update-enabled",&s)==0 || errno!=ENOENT)
        return false;
    return marker("/etc/banana/sm7750-pirry-owner-test","sm7750-pirry-owner-test-v1\n") &&
        banana::sm7750owner::admitted(model) &&
        exact_env("BANANA_SM7750_SA_TOP_LEASE",model) &&
        exact_env("BANANA_TOP","DSI-1") && exact_env("BANANA_BOTTOM","DSI-2") &&
        exact_env("BANANA_TOP_ROTATION","270") && exact_env("BANANA_SYSTEM","saturn") &&
        exact_env("BANANA_SATURN_OWNER_TEST","1") &&
        exact_env("BANANA_SATURN_OWNER_TEST_SESSION","sm7750-pirry-owner-test-v1") &&
        exact_env("BANANA_SATURN_SM7750_NATIVE","1") &&
        exact_env("SDL_VIDEODRIVER","offscreen") && exact_env("SDL_BANANA_PANELS","top") &&
        exact_env("SDL_BANANA_TOP","DSI-1") && lease_descriptor(getenv("BANANA_DRM_LEASE_FD")) &&
        sm_saturn::upper([](unsigned long request,void *value){
            return ioctl(atoi(getenv("BANANA_DRM_LEASE_FD")),request,value)==0;
        });
}
