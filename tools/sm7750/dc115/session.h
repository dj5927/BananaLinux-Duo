// SPDX-License-Identifier: GPL-2.0-or-later
#define BANANA_SM7750_OWNER_TEST 1
#include "sm7750-owner-test.h"
#include "display.h"
static bool shared_display(const char *model, int fd)
{
    if (!model || geteuid()!=1000 || getuid()!=1000 ||
        !banana::sm7750owner::admitted(model) ||
        !banana_marker("/etc/banana/sm7750-flycast-owner-test","sm7750-flycast-owner-test-v1\n") ||
        !banana_env("BANANA_SM7750_SA_TOP_LEASE",model) ||
        !banana_env("BANANA_SYSTEM","dreamcast") ||
        !banana_env("BANANA_TOP","DSI-1") || !banana_env("BANANA_BOTTOM","DSI-2") ||
        !banana_env("BANANA_TOP_ROTATION","270")) return false;
    return sm_saturn::upper([fd](unsigned long request,void *arg){
        return ioctl(fd,request,arg)==0;
    });
}
// Init compares both namespaces before dropping privileges. The game user
// cannot stat PID 1's namespace directly. Verify its own id against init's file.
static bool shared_net(const struct stat &ns) {
    std::string expected=std::to_string(ns.st_dev)+":"+std::to_string(ns.st_ino)+"\n";
    return banana_marker("/run/banana-dc-net",expected.c_str());
}
