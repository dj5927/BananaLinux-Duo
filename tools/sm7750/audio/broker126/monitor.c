#include <stdlib.h>
#include <fcntl.h>
#include "../jack119/jack.h"

/* The caller owns the FD. Subscribe only inside the validated jack reader. */
struct jack *eliza_create(int fd)
{
    int flags = fcntl(fd, F_GETFL);
    if (flags < 0 || (flags & O_ACCMODE) != O_RDONLY || !(flags & O_NONBLOCK))
        return NULL;
    struct jack *j = calloc(1, sizeof *j);
    if (j && jack_start(j, fd)) {
        free(j);
        return NULL;
    }
    return j;
}

int eliza_next(struct jack *j, int fd)
{
    if (!j || fd != j->fd || !j->numid) return -2;
    int result = jack_step(j);
    return j->numid ? result : -2;
}

void eliza_destroy(struct jack *j)
{
    free(j);
}
