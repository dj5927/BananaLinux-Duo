/* Offline prototype. Caller must independently authenticate model, media,
 * release, slot and rollback policy before constructing a slot_pin. */
#ifndef BANANA_SLOT_VIEW_H
#define BANANA_SLOT_VIEW_H
#include <endian.h>
#include <fcntl.h>
#include <linux/loop.h>
#include <stdint.h>
#ifdef SM7750_PID1_HASH
#include <stdio.h>
static int sha256_from_fd(int,uint64_t,char [65]);
#else
#include <openssl/evp.h>
#endif
#include <string.h>
#include <sys/stat.h>
#include <unistd.h>

#define REGION_BYTES (UINT64_C(1) << 30)
#define VIEW_FLAGS (LO_FLAGS_READ_ONLY | LO_FLAGS_AUTOCLEAR)
struct slot_pin {
    char slot;
    uint64_t bytes;
    unsigned char digest[32];
};

static int view_plan(int fd, uint64_t capacity, const struct slot_pin *pin,
                     struct loop_config *config)
{
    memset(config, 0, sizeof(*config));
    int flags = fcntl(fd, F_GETFL);
    if (flags < 0 || (flags & O_ACCMODE) != O_RDONLY ||
        capacity != REGION_BYTES * 2 || (pin->slot != 'A' && pin->slot != 'B') ||
        !pin->bytes || pin->bytes > REGION_BYTES || pin->bytes % 4096)
        return 0;
    config->fd = (uint32_t)fd;
    config->info.lo_flags = VIEW_FLAGS;
    config->info.lo_offset = pin->slot == 'B' ? REGION_BYTES : 0;
    config->info.lo_sizelimit = pin->bytes;
    return 1;
}

/* Verify bytes read from the proposed bounded view. Offset is zero for
 * a mapped view. The offline harness uses the backing file directly. */
static int check_view_bytes(int fd, uint64_t start, const struct slot_pin *pin)
{
    if ((start != 0 && start != REGION_BYTES) || !pin->bytes ||
        pin->bytes > REGION_BYTES || pin->bytes % 4096) return 0;
    unsigned char header[96];
    if (pread(fd,header,sizeof(header),(off_t)start)!=(ssize_t)sizeof(header))
        return 0;
    uint64_t used;
    memcpy(&used, header + 40, sizeof(used));
    used = le64toh(used);
    if (memcmp(header, "hsqs", 4) || header[28] != 4 || header[29] ||
        header[30] || header[31] || used < 96 || used > pin->bytes ||
        pin->bytes - used >= 4096) {
        return 0;
    }
#ifdef SM7750_PID1_HASH
    /* PID1 reads the already bounded loop from offset zero only. */
    char actual[65], expected[65];
    if (start || !sha256_from_fd(fd,pin->bytes,actual)) return 0;
    for (unsigned i=0;i<32;i++)
        snprintf(expected+2*i,3,"%02x",(unsigned)pin->digest[i]);
    return !memcmp(actual,expected,sizeof(expected));
#else
    unsigned char buf[65536], got[EVP_MAX_MD_SIZE];
    unsigned int size = 0;
    EVP_MD_CTX *ctx = EVP_MD_CTX_new();
    int ok = ctx && EVP_DigestInit_ex(ctx, EVP_sha256(), NULL);
    for (uint64_t pos = 0; ok && pos < pin->bytes;) {
        size_t n = pin->bytes - pos > sizeof(buf) ? sizeof(buf) : pin->bytes - pos;
        if (pread(fd, buf, n, (off_t)(start + pos)) != (ssize_t)n) {
            ok = 0;
            break;
        }
        ok = EVP_DigestUpdate(ctx, buf, n);
        pos += n;
    }
    ok = ok && EVP_DigestFinal_ex(ctx, got, &size) && size == 32 &&
         !memcmp(got, pin->digest, 32);
    EVP_MD_CTX_free(ctx);
    return ok;
#endif
}

/* Kernel status must refer to the opened backing inode, not merely
 * another partition with the same slot length. */
static int view_matches(const struct loop_config *plan, const struct stat *backing,
                        const struct loop_info64 *info, uint64_t capacity,
                        int readonly, dev_t loop_device, dev_t mounted_device)
{
    return S_ISBLK(backing->st_mode) && backing->st_rdev && loop_device &&
           loop_device != backing->st_rdev && mounted_device == loop_device &&
           info->lo_device == backing->st_dev && info->lo_inode == backing->st_ino &&
           info->lo_rdevice == backing->st_rdev && info->lo_flags == VIEW_FLAGS &&
           info->lo_offset == plan->info.lo_offset && readonly == 1 &&
           info->lo_sizelimit == plan->info.lo_sizelimit &&
           capacity == plan->info.lo_sizelimit;
}
#endif
