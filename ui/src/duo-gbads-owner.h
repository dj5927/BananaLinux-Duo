// SPDX-License-Identifier: GPL-3.0-or-later
#pragma once
#include <cstdint>
#include <cerrno>
#include <algorithm>
#include <cmath>
#include <cstring>
#include <string_view>
#include <vector>
#include <fcntl.h>
#include <sys/stat.h>
#include <sys/statvfs.h>
#include <unistd.h>
#include "input.h"
#ifdef BANANA_DUO_GBADS_OWNER
#include "gbads-lower-owner.h"
#endif
namespace banana {
class DuoGbadsOwner {
public:
    static constexpr char route[]="/usr/libexec/banana/run-gbads-lite %ROM%";
    static constexpr char launcher[]="/usr/libexec/banana/run-gbads-lite";
    static constexpr char executable[]="/usr/lib/banana/gbads/lite/gba-ds";
    static bool exactRoute(std::string_view r) {return r==route;}
    static bool stockRoute(std::string_view r) {
        return !exactRoute(r)&&(r.find("run-gbads")!=r.npos||r.find("/banana-play.sh")!=r.npos||
                r.find("/store/apps/gbads/launch.sh")!=r.npos);
    }
    static bool qualified() {
#ifdef BANANA_DUO_GBADS_OWNER
        constexpr char marker[]="duolite-gbads-lower-owner-v1\n";
        int fd=::open("/etc/banana/duolite-gbads-owner-qualified",O_RDONLY|O_NOFOLLOW|O_NONBLOCK|O_CLOEXEC);
        if(fd<0)return false;
        struct stat s{};struct statvfs v{};char text[sizeof marker]{};
        bool good=!fstat(fd,&s)&&S_ISREG(s.st_mode)&&s.st_uid==0&&!(s.st_mode&022)&&
            !fstatvfs(fd,&v)&&(v.f_flag&ST_RDONLY)&&s.st_size==sizeof marker-1&&
            read(fd,text,sizeof text)==sizeof marker-1&&!memcmp(text,marker,sizeof marker-1);
        close(fd);
        return good&&immutableExecutable(launcher)&&immutableExecutable(executable);
#else
        return false;
#endif
    }
    // Separate immutable private SD owner-test admission, never qualified().
    static bool ownerTest() {
#ifdef BANANA_DUO_GBADS_OWNER
        struct stat st{};
        return ::lstat("/etc/banana/update-enabled",&st)<0&&errno==ENOENT&&
            ::lstat("/etc/banana/duolite-gbads-owner-qualified",&st)<0&&errno==ENOENT&&
            exactMarker("/etc/banana/board","duolite\n")&&
            exactMarker("/etc/banana/owner-local-test-only","duolite-owner-local-sd-test-not-ota-v1.0\n")&&
            exactMarker("/etc/banana/duolite-gbads-owner-test","duolite-gbads-owner-test-v1\n")&&
            immutableExecutable(launcher)&&immutableExecutable(executable);
#else
        return false;
#endif
    }
    DuoGbadsOwner()=default;
    ~DuoGbadsOwner(){revoke();}
    DuoGbadsOwner(const DuoGbadsOwner&)=delete;
    DuoGbadsOwner& operator=(const DuoGbadsOwner&)=delete;
    bool create(double at) {
#ifdef BANANA_DUO_GBADS_OWNER
        if(!gbads_owner_create(&owner))return false;
        raster.resize(GBADS_LOWER_PIXELS);started=at;return true;
#else
        (void)at;return false;
#endif
    }
    bool childEnvironment() {
        unsetenv("BANANA_GBADS_LOWER_FD");unsetenv("BANANA_GBADS_LOWER_GENERATION");
#ifdef BANANA_DUO_GBADS_OWNER
        return gbads_owner_child_environment(&owner);
#else
        return false;
#endif
    }
    bool allocated() const {
#ifdef BANANA_DUO_GBADS_OWNER
        return owner.transport!=nullptr;
#else
        return false;
#endif
    }
    void revoke() {
#ifdef BANANA_DUO_GBADS_OWNER
        gbads_owner_close(&owner);
#endif
    }
    /* Display owns and dispatches actual DP-1 flips. Keep an accepted
       token pending even through pause; no Home/dashboard drawing until
       child reaped and the Display's pending buffer drained/revoked. */
    template<class Display> bool step(Display& d,double now,bool awake) {
#ifdef BANANA_DUO_GBADS_OWNER
        if(!allocated())return false;
        if(auto token=d.takeDuoGbadsLowerAck())(void)gbads_owner_ack(&owner,token);
        if(!gbads_lower_live(owner.transport,owner.generation))return false;
        if(!gbads_load(&owner.transport->attached)&&now-started>3000)return fail();
        // A real suspended clock may not advance. Cancel the active epoch
        // before timeout evaluation, then wait for the exact resumed flip.
        if(!awake) {
            gbads_owner_set_active(&owner,false);
            if(owner.pending)pendingAt=now;
            return true;
        }
        if(owner.pending&&now-pendingAt>250)return fail();
        const bool active=gbads_owner_set_active(&owner,true);
        if(active) {
            const auto ep=gbads_lower_epoch(owner.transport,owner.generation);
            if(ep!=owner.touch.epoch) {
                owner.touch.epoch=ep;owner.touch.down=false;
                owner.touch.blocked=physicalDown||blockedUntilUp;
            }
            if(ep!=activationEpoch) {activationEpoch=ep;activationAt=now;}
            if(gbads_load(&owner.transport->displayed_epoch)!=ep && now-activationAt>3000)
                return fail();
        }
        if(active&&!owner.pending&&!d.flipPending()) {
            if(auto seq=gbads_owner_take(&owner,raster.data(),raster.size())) {
                const auto token=d.presentDuoGbadsLower(raster.data());
                if(!token||!gbads_owner_submitted(&owner,seq,token))return fail();
                pendingAt=now;
            }
        }
        return true;
#else
        (void)d;(void)now;(void)awake;return false;
#endif
    }
    void cancelTouch() {
#ifdef BANANA_DUO_GBADS_OWNER
        if(allocated())gbads_owner_set_active(&owner,false);
#endif
    }
    /* Owner receives only primary physical lower touch and never opens
       Banana's game menu. The native guest receives pad/buttons itself. */
    void input(const InputEvent& e) {
#ifdef BANANA_DUO_GBADS_OWNER
        if(!allocated()||e.screen!=1||!e.touchPrimary||
           (e.type!=InputEvent::TOUCH_DOWN&&e.type!=InputEvent::TOUCH_MOVE&&e.type!=InputEvent::TOUCH_UP))return;
        if(e.touchCancelled||!std::isfinite(e.x)||!std::isfinite(e.y)) {
            cancelTouch();physicalDown=false;blockedUntilUp=false;contact=-1;return;
        }
        const bool down=e.type!=InputEvent::TOUCH_UP;
        // TouchSlots can hand primary status to a different finger. Do not
        // convert another contact's MOVE into a new click.
        if(e.type==InputEvent::TOUCH_DOWN) {
            if(physicalDown) {cancelTouch();blockedUntilUp=true;}
            physicalDown=true;contact=e.touchId;
        } else if(!physicalDown || contact!=e.touchId) {
            if(down){cancelTouch();blockedUntilUp=true;return;}
        }
        if(!down)physicalDown=false;
        const auto x=static_cast<uint32_t>(std::max(0.f,std::min(e.x,1279.f)));
        const auto y=static_cast<uint32_t>(std::max(0.f,std::min(e.y,959.f)));
        if(blockedUntilUp) {
            if(!down){blockedUntilUp=false;(void)gbads_owner_touch(&owner,false,x,y);}
            return;
        }
        (void)gbads_owner_touch(&owner,down,x,y);
#else
        (void)e;
#endif
    }
    void suspendBoundary() {
#ifdef BANANA_DUO_GBADS_OWNER
        if(allocated()) {
            gbads_owner_set_active(&owner,false);
            if(physicalDown)blockedUntilUp=true;
        }
#endif
    }
private:
    static bool exactMarker(const char* path,const char* value) {
        int fd=::open(path,O_RDONLY|O_NOFOLLOW|O_NONBLOCK|O_CLOEXEC);
        if(fd<0)return false;
        struct stat st{};struct statvfs v{};char text[128]{};
        size_t n=std::strlen(value);
        bool good=n<sizeof text&&!fstat(fd,&st)&&S_ISREG(st.st_mode)&&st.st_uid==0&&!(st.st_mode&022)&&
            !fstatvfs(fd,&v)&&(v.f_flag&ST_RDONLY)&&st.st_size==static_cast<off_t>(n)&&
            read(fd,text,sizeof text)==static_cast<ssize_t>(n)&&!memcmp(text,value,n);
        close(fd);return good;
    }
    static bool immutableExecutable(const char* path) {
        int fd=::open(path,O_RDONLY|O_NOFOLLOW|O_NONBLOCK|O_CLOEXEC);
        if(fd<0)return false;
        struct stat s{};struct statvfs v{};
        bool good=!fstat(fd,&s)&&S_ISREG(s.st_mode)&&s.st_uid==0&&!(s.st_mode&022)&&
            (s.st_mode&0111)&&!fstatvfs(fd,&v)&&(v.f_flag&ST_RDONLY);
        close(fd);return good;
    }
#ifdef BANANA_DUO_GBADS_OWNER
    bool fail(){gbads_lower_fail(owner.transport);return false;}
    gbads_lower_owner owner{};
    std::vector<uint32_t> raster;
    double started=0,pendingAt=0,activationAt=0;
    uint32_t activationEpoch=0;
    int contact=-1;
    bool physicalDown=false,blockedUntilUp=false;
#endif
};
}
