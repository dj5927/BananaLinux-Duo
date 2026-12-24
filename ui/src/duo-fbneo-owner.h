// SPDX-License-Identifier: GPL-3.0-or-later
#pragma once
#include <cstdint>
#include <cstdlib>
#include <cstring>
#include <vector>
#include <string>
#include <fcntl.h>
#include <unistd.h>
#include <sys/mman.h>
#include <sys/stat.h>
#include <sys/statvfs.h>
#include <sys/syscall.h>
#ifdef BANANA_DUO_FBNEO_OWNER
#include "fbneo-dual-transport.h"
#endif
namespace banana {
class DuoFbneoOwner {
public:
    DuoFbneoOwner()=default;
    DuoFbneoOwner(const DuoFbneoOwner&)=delete;
    DuoFbneoOwner& operator=(const DuoFbneoOwner&)=delete;
    ~DuoFbneoOwner(){revoke();}
    static constexpr const char* fdEnv="BANANA_FBNEO_DUAL_FD";
    static constexpr const char* genEnv="BANANA_FBNEO_DUAL_GENERATION";
    static bool qualified() {
#ifdef BANANA_DUO_FBNEO_OWNER
        int f=open("/etc/banana/duolite-fbneo-dual-qualified",O_RDONLY|O_CLOEXEC|O_NOFOLLOW|O_NONBLOCK);
        if(f<0)return false;
        struct stat s{};struct statvfs v{};
        constexpr char marker[]="duolite-fbneo-dual-owner-v2\n";
        char content[sizeof marker]={};
        bool ok=!fstat(f,&s)&&S_ISREG(s.st_mode)&&s.st_uid==0&&!(s.st_mode&022)&&
          !fstatvfs(f,&v)&&(v.f_flag&ST_RDONLY)&&s.st_size==sizeof marker-1&&
          read(f,content,sizeof content)==sizeof marker-1&&!memcmp(content,marker,sizeof marker-1);
        close(f);return ok;
#else
        return false;
#endif
    }
    bool create() {
#ifdef BANANA_DUO_FBNEO_OWNER
        if(fd>=0||!fbneo_dual_atomic_available())return false;
        if(syscall(SYS_getrandom,&generation,sizeof generation,0)!=sizeof generation||!generation)return false;
        int raw=syscall(SYS_memfd_create,"banana-fbneo-owner",MFD_CLOEXEC|MFD_ALLOW_SEALING);
        if(raw<0)return false;
        fd=fcntl(raw,F_DUPFD_CLOEXEC,10);close(raw);
        if(fd<0)return false;
        if(ftruncate(fd,sizeof(fbneo_dual_transport))||fcntl(fd,F_ADD_SEALS,F_SEAL_GROW|F_SEAL_SHRINK|F_SEAL_SEAL)){
            revoke();return false;
        }
        void* map=mmap(nullptr,sizeof(fbneo_dual_transport),PROT_READ|PROT_WRITE,MAP_SHARED,fd,0);
        if(map==MAP_FAILED){revoke();return false;}
        transport=static_cast<fbneo_dual_transport*>(map);
        if(!fbneo_dual_init(transport,generation)){revoke();return false;}
        return true;
#else
        return false;
#endif
    }
    bool allocated() const {
#ifdef BANANA_DUO_FBNEO_OWNER
        return transport!=nullptr;
#else
        return false;
#endif
    }
    void childEnvironment() {
        unsetenv(fdEnv);unsetenv(genEnv);
#ifdef BANANA_DUO_FBNEO_OWNER
        if(!allocated())return;
        if(fcntl(fd,F_SETFD,0)||setenv(fdEnv,std::to_string(fd).c_str(),1)||
          setenv(genEnv,std::to_string(generation).c_str(),1)){
            unsetenv(fdEnv);unsetenv(genEnv);close(fd);fd=-1;
        }
#endif
    }
    void revoke() {
#ifdef BANANA_DUO_FBNEO_OWNER
        if(transport){fbneo_dual_revoke(transport);munmap(transport,sizeof(*transport));transport=nullptr;}
        if(fd>=0){close(fd);fd=-1;}
#endif
        visible=false;pending=0;epoch=0;
    }
    bool failed() const {
#ifdef BANANA_DUO_FBNEO_OWNER
        return allocated()&&(!fbneo_dual_live(transport,generation)||fbneo_dual_load(&transport->producer_failed));
#else
        return false;
#endif
    }
    bool producerPaused() const {
#ifdef BANANA_DUO_FBNEO_OWNER
        return allocated()&&fbneo_dual_load(&transport->producer_paused);
#else
        return false;
#endif
    }
    bool setActive(bool active) {
#ifdef BANANA_DUO_FBNEO_OWNER
        if(!allocated())return false;
        const auto serial=fbneo_dual_load(&transport->producer_pause_serial);
        const bool transition=serial!=producerSerial;
        if(transition){producerSerial=serial;fbneo_dual_set_paused(transport,true);}
        active=active&&!failed()&&!producerPaused();
        fbneo_dual_set_paused(transport,!active);
        const auto now=fbneo_dual_epoch(transport,generation);
        if(now!=epoch || transition) { epoch=now;visible=false;return true; }
#endif
        return false;
    }
    bool active() const {return epoch!=0;}
    bool videoVisible() const {return visible;}
    uint32_t pendingSequence() const {return pending;}
    double pendingAt() const {return started;}
    const uint32_t* raster() const {return pixels.data();}
    uint32_t take() {
#ifdef BANANA_DUO_FBNEO_OWNER
        if(!active()||pending||!allocated())return 0;
        duo_fbneo_frame frame{};
        auto* slot=fbneo_dual_take(transport,generation,last,epoch,&frame);
        if(!slot)return 0;
        pixels.resize(1280u*960u);
        duo_fbneo_surface dst={reinterpret_cast<uint8_t*>(pixels.data()),1280u*4u,pixels.size()*4u,1280,960};
        const uint32_t seq=slot->seq;
        const bool ok=duo_fbneo_draw(DUO_FBNEO_LITE,DUO_FBNEO_BOTTOM_NATIVE0,&frame,&dst);
        fbneo_dual_release(slot);
        if(!ok||fbneo_dual_epoch(transport,generation)!=epoch)return 0;
        last=seq;return seq;
#else
        return 0;
#endif
    }
    void submitted(uint32_t seq,double now) { pending=seq;pendingEpoch=epoch;started=now; }
    bool acknowledged(uint32_t seq) {
        if(!pending||pending!=seq)return false;
        pending=0;
#ifdef BANANA_DUO_FBNEO_OWNER
        if(allocated()&&epoch&&pendingEpoch==epoch&&fbneo_dual_displayed(transport,generation,seq,epoch)){
            visible=true;return true;
        }
#endif
        return false;
    }
private:
#ifdef BANANA_DUO_FBNEO_OWNER
    int fd=-1;uint32_t generation=0,producerSerial=0;fbneo_dual_transport* transport=nullptr;
#endif
    std::vector<uint32_t> pixels;
    uint32_t epoch=0,last=0,pending=0,pendingEpoch=0;
    double started=0;bool visible=false;
};
}
