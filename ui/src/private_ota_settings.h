// SPDX-License-Identifier: MIT
#pragma once
// UI visibility/selection only. The dedicated Python verifier and updater
// remain the sole authority for live SD, signed manifest and actual byte writes.
#include <cerrno>
#include <fcntl.h>
#include <initializer_list>
#include <string>
#include <sys/stat.h>
#include <unistd.h>

namespace banana::private_ota_settings {
inline bool absent(const std::string& path) {
    struct stat s{};
    return ::lstat(path.c_str(), &s) != 0 && errno == ENOENT;
}
inline bool directory(const std::string& path, uid_t uid, gid_t gid) {
    struct stat s{};
    return ::lstat(path.c_str(), &s) == 0 && S_ISDIR(s.st_mode) &&
        s.st_uid == uid && s.st_gid == gid && !(s.st_mode & 0022);
}
inline std::string ownedFile(const std::string& path, size_t cap, int mode, uid_t uid, gid_t gid) {
    int fd = ::open(path.c_str(), O_RDONLY | O_NOFOLLOW | O_NONBLOCK | O_CLOEXEC);
    if (fd < 0) return {};
    struct stat s{};
    if (::fstat(fd, &s) != 0 || !S_ISREG(s.st_mode) || s.st_uid != uid || s.st_gid != gid ||
        (mode >= 0 ? (s.st_mode & 07777) != (mode_t)mode : (s.st_mode & 0022) != 0) ||
        s.st_size <= 0 || (unsigned long long)s.st_size > cap) {
        ::close(fd); return {};
    }
    std::string result((size_t)s.st_size, '\0');
    size_t n = 0;
    while (n < result.size()) {
        ssize_t got = ::read(fd, &result[n], result.size() - n);
        if (got < 0 && errno == EINTR) continue;
        if (got <= 0) { result.clear(); break; }
        n += (size_t)got;
    }
    char extra;
    if (!result.empty() && ::read(fd, &extra, 1) != 0) result.clear();
    ::close(fd);
    return result;
}
inline bool profile(const std::string& root, uid_t uid = 0, gid_t gid = 0) {
    // root == "" is the actual immutable runtime; nonempty test roots are
    // used only by the source fixture, never from runtime environment input.
    const std::string etc = root + "/etc", d = etc + "/banana/";
    if (!directory(etc, uid, gid) || !directory(etc + "/banana", uid, gid)) return false;
    if (!absent(d + "owner-root-incomplete") || !absent(d + "update-enabled") ||
        ownedFile(d + "board",256,-1,uid,gid) != "duolite\n" ||
        ownedFile(d + "update-family",256,-1,uid,gid) != "duolite-rgds-v1\n" ||
        ownedFile(d + "owner-local-test-only",256,0644,uid,gid) != "duolite-owner-local-sd-test-not-ota-v1.0\n" ||
        ownedFile(d + "private-ota-enabled",256,0444,uid,gid) != "duolite-private-local-ota-test-v1\n") return false;
    const auto identity = ownedFile(d + "private-ota-identity.json",16384,0444,uid,gid);
    const auto key = ownedFile(d + "private-ota-public.pem",4096,0444,uid,gid);
    const std::string begin = "-----BEGIN PUBLIC KEY-----\n", end = "-----END PUBLIC KEY-----\n";
    return identity.size() > 2 && identity.front() == '{' && identity.back() == '\n' &&
        key.size() > begin.size() + end.size() && key.compare(0,begin.size(),begin) == 0 &&
        key.compare(key.size()-end.size(),end.size(),end) == 0;
}
inline bool packagePath(const std::string& path, const std::string& dir = "/data/banana/updates/") {
    const std::string prefix = dir + "banana-duolite-rgds-", suffix = ".update.tar";
    if (path.size() <= prefix.size() + suffix.size() || path.size() > prefix.size() + suffix.size() + 64 ||
        path.compare(0,prefix.size(),prefix) != 0 || path.compare(path.size()-suffix.size(),suffix.size(),suffix) != 0) return false;
    for (size_t i=prefix.size();i<path.size()-suffix.size();++i) {
        const unsigned char c=path[i];
        if (!((c>='0'&&c<='9')||(c>='a'&&c<='z')||(c>='A'&&c<='Z')||c=='.'||c=='+'||c=='-')) return false;
    }
    return true;
}
inline bool ordinary(const std::string& path, long long max, long long exact = 0) {
    struct stat s{};
    return ::lstat(path.c_str(),&s)==0 && S_ISREG(s.st_mode) && s.st_size>0 &&
        s.st_size<=max && (!exact || s.st_size==exact);
}
inline bool triplet(const std::string& path) {
    for (const char* d : {"/data", "/data/banana", "/data/banana/updates"}) {
        struct stat s{};
        if (::lstat(d,&s)!=0 || !S_ISDIR(s.st_mode)) return false;
    }
    return packagePath(path) && ordinary(path, (1LL<<30)+(128LL<<20)) &&
        ordinary(path+".owner-manifest.json",16384) && ordinary(path+".owner-manifest.sig",64,64);
}
struct StatusStamp {
    bool present=false;
    dev_t device=0;
    ino_t inode=0;
    long long sec=0,nsec=0;
};
inline bool captureStatus(const std::string& path,StatusStamp& stamp,uid_t uid=0,gid_t gid=0) {
    stamp={};
    struct stat s{};
    if (::lstat(path.c_str(),&s)!=0) return errno==ENOENT;
    if (!S_ISREG(s.st_mode) || s.st_uid!=uid || s.st_gid!=gid || (s.st_mode&0022)) return false;
    stamp.present=true;stamp.device=s.st_dev;stamp.inode=s.st_ino;
    stamp.sec=s.st_mtim.tv_sec;stamp.nsec=s.st_mtim.tv_nsec;
    return true;
}
inline std::string freshStatus(const std::string& path,const StatusStamp& previous,uid_t uid=0,gid_t gid=0) {
    StatusStamp now;
    if(!captureStatus(path,now,uid,gid) || !now.present) return {};
    if(previous.present && previous.device==now.device && previous.inode==now.inode &&
       previous.sec==now.sec && previous.nsec==now.nsec) return {};
    return ownedFile(path,256,-1,uid,gid);
}
} // namespace banana::private_ota_settings
