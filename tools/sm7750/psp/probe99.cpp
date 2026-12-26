#include "channel97.h"
#include <fcntl.h>
#include <poll.h>

int main() {
    auto number = getenv("BANANA_PSP_CONTROL");
    if (!lowerChannel(getenv("BANANA_SA_PAUSE_FILE"), number)) return 2;
    int fd = atoi(number);
    int lease = atoi(getenv("BANANA_DRM_LEASE_FD"));
    if (lease == fd || fcntl(lease, F_GETFD) < 0) return 3;
    if (send(fd, "G", 1, 0) != 1) return 4;
    pollfd item{fd, POLLIN, 0};
    char cmd;
    if (poll(&item, 1, 3000) != 1 || recv(fd, &cmd, 1, 0) != 1 || cmd != 'P') return 5;
    return send(fd, "M", 1, 0) != 1;
}
