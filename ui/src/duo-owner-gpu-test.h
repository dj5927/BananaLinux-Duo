#pragma once
#include "duo-easyrpg-owner.h"
#include <string_view>
namespace banana::duo_owner_gpu_test {
enum class Kind { None, Psp, Ps2, Pirry, Flycast };
inline constexpr char psp[]="/usr/libexec/banana/run-owner-ppsspp %ROM%";
inline constexpr char ps2[]="/usr/libexec/banana/run-owner-armsx2 %ROM%";
inline constexpr char pirry[]="/usr/libexec/banana/run-pirry-owner-test %ROM%";
inline constexpr char flycast[]="/usr/libexec/banana/run-owner-flycast %ROM%";
inline Kind classify(std::string_view system,std::string_view route) {
    if(system=="psp" && route==psp)return Kind::Psp;
    if(system=="ps2" && route==ps2)return Kind::Ps2;
    if(system=="saturn" && route==pirry)return Kind::Pirry;
    if(system=="dreamcast" && route==flycast)return Kind::Flycast;
    return Kind::None;
}
inline bool reserved(std::string_view route) {
    return route==psp || route==ps2 || route==pirry || route==flycast;
}
inline const char* launcher(Kind k) {
    switch(k) {
    case Kind::Psp:return "/usr/libexec/banana/run-owner-ppsspp";
    case Kind::Ps2:return "/usr/libexec/banana/run-owner-armsx2";
    case Kind::Pirry:return "/usr/libexec/banana/run-pirry-owner-test";
    case Kind::Flycast:return "/usr/libexec/banana/run-owner-flycast";
    default:return nullptr;
    }
}
inline bool ready(Kind k) {
    using duo_easyrpg::ownerTestMarker;
    struct stat s{};
    if(k==Kind::None || lstat("/etc/banana/update-enabled",&s)==0 || errno!=ENOENT)return false;
    if(!ownerTestMarker("/etc/banana/board","duolite\n") ||
       !ownerTestMarker("/etc/banana/update-family","duolite-rgds-v1\n") ||
       !ownerTestMarker("/etc/banana/owner-local-test-only","duolite-owner-local-sd-test-not-ota-v1.0\n"))return false;
    if(k==Kind::Pirry)
        return ownerTestMarker("/etc/banana/duolite-pirry-owner-test","duolite-pirry-owner-test-v1\n") &&
            access(launcher(k),X_OK)==0 && access("/usr/lib/banana/owner-saturn-test/yabasanshiro",X_OK)==0;
    if(k==Kind::Flycast)
        return ownerTestMarker("/etc/banana/duolite-flycast-sa-owner-test","duolite-easycast-sa-top-owner-test-v1\n") &&
            access(launcher(k),X_OK)==0 && access("/usr/lib/banana/owner-easycast-test/flycast",X_OK)==0;
    return ownerTestMarker("/etc/banana/owner-gpu-test","duolite-owner-gpu-test-v1\n") &&
        access(launcher(k),X_OK)==0 &&
        (k!=Kind::Ps2 || access("/usr/lib/banana/owner-gpu-test/armsx2/armsx2-presenter",X_OK)==0) &&
        access(k==Kind::Psp?"/usr/lib/banana/owner-gpu-test/ppsspp/PPSSPPSDL":
            "/usr/lib/banana/owner-gpu-test/armsx2/armsx2-sdl",X_OK)==0;
}
}
