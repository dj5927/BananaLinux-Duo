// SPDX-License-Identifier: GPL-3.0-or-later
#pragma once
#include "duolite-raw-save.h"
#include <sys/file.h>
#include <sys/syscall.h>
#include <cstring>
#include <cstdio>
#include <cstdlib>
#include <limits.h>
#ifndef BDS_FSYNC
#define BDS_FSYNC fsync
#endif
#ifndef BDS_RENAME
#define BDS_RENAME renameat
#endif
namespace bananads {
// One conservative directory-wide cooperative lock: aliases (including exFAT
// case variants and archives) cannot get different locks. Canonical inode and
// exact last committed raw bytes are also checked before every replacement.
// POSIX rename is NOT an inode compare-and-swap against noncooperative writers.
inline constexpr char nds_lock[]=".banana-nds-write.lock";
inline constexpr char nds_next[]=".bds-next.tmp";
inline constexpr char nds_backup[]=".bds-recovery.raw";
inline constexpr char nds_meta[]=".bds-recovery.meta";
inline bool tx_absent(int d,const std::string& n) {
    struct stat s{};
    return fstatat(d,n.c_str(),&s,AT_SYMLINK_NOFOLLOW)<0 && errno==ENOENT;
}
inline int tx_dir(const std::string& p) {
    if(p.empty()||p[0]!='/'||p.size()>=PATH_MAX)return -1;
    int d=open("/",O_RDONLY|O_DIRECTORY|O_CLOEXEC);
    size_t pos=1;
    while(d>=0&&pos<p.size()) {
        size_t end=p.find('/',pos);
        std::string n=p.substr(pos,end-pos);
        if(n.empty()||n=="."||n==".."){close(d);return -1;}
        int next=openat(d,n.c_str(),O_RDONLY|O_DIRECTORY|O_NOFOLLOW|O_CLOEXEC);
        close(d);d=next;
        if(end==std::string::npos)break;
        pos=end+1;
    }
    return d;
}
inline bool tx_write(int fd,const uint8_t* p,size_t n) {
    while(n) {
        ssize_t z=write(fd,p,n);
        if(z<0&&errno==EINTR)continue;
        if(z<=0)return false;
        p+=z;n-=z;
    }
    return true;
}
inline bool tx_read(int d,const std::string& name,std::vector<uint8_t>& b,struct stat& st) {
    int fd=openat(d,name.c_str(),O_RDONLY|O_NOFOLLOW|O_NONBLOCK|O_CLOEXEC);
    if(fd<0)return false;
    struct stat a{},after{},current{};
    bool ok=fstat(fd,&a)==0&&S_ISREG(a.st_mode)&&a.st_nlink==1&&a.st_size>0&&raw_size(a.st_size);
    if(ok) {
        b.resize(a.st_size);
        size_t pos=0;
        while(pos<b.size()) {
            ssize_t z=read(fd,b.data()+pos,b.size()-pos);
            if(z<0&&errno==EINTR)continue;
            if(z<=0){ok=false;break;}
            pos+=z;
        }
        ok=ok&&fstat(fd,&after)==0&&fstatat(d,name.c_str(),&current,AT_SYMLINK_NOFOLLOW)==0&&
            raw_same_stat(a,after)&&raw_same_stat(a,current)&&current.st_nlink==1;
    }
    if(close(fd))ok=false;
    if(ok)st=after;else b.clear();
    return ok;
}
class RawTx {
    int d_=-1,lockfd_=-1;
    std::string path_,name_;
    bool present_=false,armed_=false;
    size_t chip_=0;
    struct stat prior_{};
    std::vector<uint8_t> base_;
    bool clear() const {
        return tx_absent(d_,nds_next)&&tx_absent(d_,nds_backup)&&tx_absent(d_,nds_meta)&&tx_absent(d_,name_+".tmp");
    }
    bool same_dir() const {
        int fresh=tx_dir(path_);struct stat a{},b{};
        bool ok=fresh>=0&&fstat(fresh,&a)==0&&fstat(d_,&b)==0&&a.st_dev==b.st_dev&&a.st_ino==b.st_ino;
        if(fresh>=0)close(fresh);
        return ok;
    }
    bool unchanged() const {
        struct stat lock{},actual{};
        if(!same_dir()||lockfd_<0||fstat(lockfd_,&lock)||fstatat(d_,nds_lock,&actual,AT_SYMLINK_NOFOLLOW)||!raw_same_stat(lock,actual)||lock.st_nlink!=1)return false;
        if(!present_)return tx_absent(d_,name_);
        std::vector<uint8_t> current;struct stat st{};
        return tx_read(d_,name_,current,st)&&raw_same_stat(st,prior_)&&current==base_;
    }
    bool stage(const char* n,const uint8_t* data,size_t size) {
        int fd=openat(d_,n,O_WRONLY|O_CREAT|O_EXCL|O_NOFOLLOW|O_CLOEXEC,0600);
        if(fd<0)return false;
        bool ok=tx_write(fd,data,size)&&BDS_FSYNC(fd)==0;
        if(close(fd))ok=false;
        return ok;  // never erase an uncertain stage
    }
public:
    const char* phase="initial admission";
    RawTx()=default;
    RawTx(const RawTx&)=delete;
    RawTx& operator=(const RawTx&)=delete;
    ~RawTx(){if(lockfd_>=0)close(lockfd_);if(d_>=0)close(d_);}
    RawRead begin(const std::string& path,int inherited,std::vector<uint8_t>& out) {
        out.clear();
        auto pos=path.find_last_of('/');
        if(pos==std::string::npos||pos==0||inherited<3||d_>=0)return RawRead::rejected;
        path_=path.substr(0,pos);name_=path.substr(pos+1);
        if(name_.size()<5||name_.size()>=256||name_[0]=='.'||name_.substr(name_.size()-4)!=".sav"||
           name_.find_first_of("\r\n")!=std::string::npos)return RawRead::rejected;
        d_=tx_dir(path_);
        struct stat lock{},actual{};
        if(d_<0||fstat(inherited,&lock)||!S_ISREG(lock.st_mode)||lock.st_nlink!=1||
            fstatat(d_,nds_lock,&actual,AT_SYMLINK_NOFOLLOW)||!raw_same_stat(lock,actual)||
            flock(inherited,LOCK_EX|LOCK_NB)||!clear())return RawRead::rejected;
        lockfd_=fcntl(inherited,F_DUPFD_CLOEXEC,3);
        if(lockfd_<0)return RawRead::rejected;
        if(tx_absent(d_,name_))return unchanged()?RawRead::missing:RawRead::rejected;
        if(!tx_read(d_,name_,base_,prior_))return RawRead::rejected;
        present_=true;out=base_;
        return unchanged()?RawRead::valid:RawRead::rejected;
    }
    bool arm(size_t n) {
        if(!raw_size(n)||n>1048576||d_<0||(present_&&n!=base_.size())||!unchanged())return false;
        chip_=n;armed_=true;return true;
    }
    bool accepts(size_t n) const { return armed_&&n==chip_; }
    bool commit(const uint8_t* bytes,size_t n) {
        phase="snapshot validation";
        if(!armed_||n!=chip_||!bytes){errno=EINVAL;return false;}
        phase="canonical identity";
        if(!unchanged()){errno=ESTALE;return false;}
        if(present_&&memcmp(bytes,base_.data(),n)==0)return true;
        phase="recovery conflict";
        if(!clear()){errno=EEXIST;return false;}
        char meta[384];
        int len=snprintf(meta,sizeof meta,"BananaDS raw recovery v1\nname=%s\nold=%s\nbytes=%zu\n",
                         name_.c_str(),present_?"present":"absent",n);
        if(len<1||size_t(len)>=sizeof meta)return false;
        phase="metadata fsync";
        if(!stage(nds_meta,reinterpret_cast<const uint8_t*>(meta),size_t(len)))return false;
        phase="old bytes fsync";
        if(present_&&!stage(nds_backup,base_.data(),n))return false;
        phase="candidate fsync";
        if(!stage(nds_next,bytes,n))return false;
        phase="prepublication dir fsync";
        if(BDS_FSYNC(d_))return false;
        phase="canonical identity recheck";
        if(!unchanged()){errno=ESTALE;return false;}
        phase="atomic publication";
        int rc=present_?BDS_RENAME(d_,nds_next,d_,name_.c_str()):
            int(syscall(SYS_renameat2,d_,nds_next,d_,name_.c_str(),1u));
        if(rc)return false;
        phase="postpublication dir fsync";
        if(BDS_FSYNC(d_))return false;
        phase="published bytes";
        std::vector<uint8_t> now;struct stat st{};
        if(!same_dir()||!tx_read(d_,name_,now,st)||now.size()!=n||memcmp(now.data(),bytes,n))return false;
        // New bytes are now durable and checked. Retain explicit marker until
        // cleanup; if cleanup fails after publication, fail closed on reboot.
        phase="recovery cleanup";
        if(present_&&unlinkat(d_,nds_backup,0))return false;
        if(unlinkat(d_,nds_meta,0)||BDS_FSYNC(d_))return false;
        present_=true;base_=std::move(now);prior_=st;return true;
    }
};
inline int inherited_nds_lock() {
    const char* raw=getenv("BANANA_NDS_LOCK_FD");
    if(!raw||!*raw)return -1;
    char* end=nullptr;errno=0;long n=strtol(raw,&end,10);
    return errno||*end||n<3||n>INT_MAX?-1:int(n);
}
}
