// SPDX-License-Identifier: GPL-3.0-or-later
#pragma once
#include <cerrno>
#include <cstdint>
#include <fcntl.h>
#include <string>
#include <sys/stat.h>
#include <unistd.h>
#include <vector>

namespace bananads {
enum class RawRead { missing, valid, rejected };
inline bool raw_size(size_t n) {
    switch(n) {
    case 512: case 8192: case 65536: case 131072: case 262144:
    case 524288: case 1048576: case 8388608: case 16777216:
    case 67108864: return true;
    default: return false;
    }
}
inline bool raw_same_stat(const struct stat& a, const struct stat& b) {
    return a.st_dev == b.st_dev && a.st_ino == b.st_ino &&
           a.st_size == b.st_size && a.st_mtim.tv_sec == b.st_mtim.tv_sec &&
           a.st_mtim.tv_nsec == b.st_mtim.tv_nsec &&
           a.st_ctim.tv_sec == b.st_ctim.tv_sec && a.st_ctim.tv_nsec == b.st_ctim.tv_nsec;
}
inline RawRead read_raw_save(const std::string& path, std::vector<uint8_t>& out) {
    out.clear();
    struct stat tmp{};
    if (lstat((path + ".tmp").c_str(), &tmp) == 0 || errno != ENOENT)
        return RawRead::rejected;  // previous interrupted write: keep for recovery
    int fd = open(path.c_str(), O_RDONLY | O_NOFOLLOW | O_NONBLOCK | O_CLOEXEC);
    if (fd < 0) return errno == ENOENT ? RawRead::missing : RawRead::rejected;
    struct stat a{}, b{}, c{};
    bool ok = fstat(fd, &a) == 0 && S_ISREG(a.st_mode) && a.st_size > 0 && raw_size(a.st_size);
    if (ok) {
        out.resize(a.st_size);
        size_t pos = 0;
        while(pos < out.size()) {
            ssize_t n = read(fd, out.data()+pos, out.size()-pos);
            if (n < 0 && errno == EINTR) continue;
            if (n <= 0) { ok = false; break; }
            pos += n;
        }
        ok = ok && fstat(fd, &b) == 0 && lstat(path.c_str(), &c) == 0 &&
             S_ISREG(c.st_mode) && raw_same_stat(a,b) && raw_same_stat(a,c);
    }
    if (close(fd) != 0) ok = false;
    if (!ok) out.clear();
    return ok ? RawRead::valid : RawRead::rejected;
}
inline bool exact_raw_size(RawRead got, size_t file_size, size_t chip_size) {
    return got == RawRead::missing ||
           (got == RawRead::valid && raw_size(chip_size) && file_size == chip_size);
}
}
