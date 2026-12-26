#pragma once
#include <cstdlib>
#include <string>
#include <sys/socket.h>
#include <unistd.h>

// BananaFront creates the pause path using the supervisor PID before exec.
// PPSSPP must be a direct child of that supervisor.
inline bool lowerChannel(const char *marker, const char *number) {
    if (!marker || !number || getppid() <= 1 ||
        std::string(marker) != "/run/banana/rpg-pause-" + std::to_string(getppid()))
        return false;
    if (*number < '1' || *number > '9') return false;
    char *end = nullptr;
    long fd = std::strtol(number, &end, 10);
    if (*end || fd < 3 || fd > 1048576) return false;
    int kind = 0;
    socklen_t size = sizeof(kind);
    if (getsockopt(fd, SOL_SOCKET, SO_TYPE, &kind, &size) || kind != SOCK_DGRAM)
        return false;
    sockaddr_storage peer{};
    size = sizeof(peer);
    return getpeername(fd, reinterpret_cast<sockaddr *>(&peer), &size) == 0 &&
           peer.ss_family == AF_UNIX;
}
