#pragma once
#include <stdlib.h>
#include <string.h>

struct OwnerOutput {
    unsigned width, height;
    const char *name;
};

static inline struct OwnerOutput owner_output(void) {
    const char *value = getenv("BANANA_OWNER_ARMSX2_OUTPUT");
    const struct OwnerOutput low = {640, 360, "640x360"};
    const struct OwnerOutput high = {960, 540, "960x540"};
    const struct OwnerOutput invalid = {0, 0, ""};
    if (!value || !strcmp(value, low.name)) return low;
    if (!strcmp(value, high.name)) return high;
    return invalid;
}
