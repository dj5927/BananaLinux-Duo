// Fake GPU, real publisher code, actual sealed shared memory.
#include <algorithm>
#include <array>
#include <cassert>
#include <chrono>
#include <cstdint>
#include <cstring>
#include <cstdlib>
#include <fcntl.h>
#include <memory>
#include <sys/mman.h>
#include <sys/stat.h>
#include <unistd.h>
#include <vector>
#include <cstdio>
#include "owner-output.h"
using u32=uint32_t;
const unsigned W=owner_output().width,H=owner_output().height;
const size_t OWNER_FRAME_BYTES=W*H*4u;
enum class RenderAPI { Vulkan };
struct GSVector4i { GSVector4i(int,int,int,int){} };
struct GSTexture {
    enum class Format { Color };
    int GetWidth() const { return W; }
    int GetHeight() const { return H; }
    Format GetFormat() const { return Format::Color; }
    u32 tag = 0;
};
struct GSDownloadTexture {
    bool done=false;
    u32 tag=0;
    bool Poll() const {return done;}
    bool ReadTexels(GSVector4i,u32* p,int pitch){
        assert(done && pitch==W*4);
        for(u32 i=0;i<W*H;i++)p[i]=(tag<<20)|i;
        return true;
    }
    void CopyFromTexture(GSVector4i,GSTexture* t,GSVector4i,int){
        tag=t->tag;
        done=false;
    }
};
struct GSDeviceVK {
    bool flipped=false;
    static GSDeviceVK* GetInstance(){static GSDeviceVK v;return &v;}
    void ScanForCommandBufferCompletion(){}
    RenderAPI GetRenderAPI(){return RenderAPI::Vulkan;}
    bool UsesLowerLeftOrigin(){return flipped;}
    auto CreateDownloadTexture(int,int,GSTexture::Format){
        return std::make_unique<GSDownloadTexture>();
    }
};
auto* g_gs_device=GSDeviceVK::GetInstance();
#include "publisher.inc"
int main(int argc,char** argv){
    const int fd=memfd_create("test-frame",MFD_ALLOW_SEALING);
    assert(fd>=3);
    if(!W){assert(!H);puts("PASS invalid output");return 0;}
    size_t bytes=64+OWNER_FRAME_BYTES;
    assert(ftruncate(fd,argc==4?(W==640?64+960*540*4:64+640*360*4):bytes+(argc==2?1:0))==0);
    if(argc!=3)assert(fcntl(fd,F_ADD_SEALS,F_SEAL_GROW|F_SEAL_SHRINK|F_SEAL_SEAL)==0);
    char value[32];
    snprintf(value,sizeof(value),"%d",fd);
    setenv("BANANA_OWNER_ARMSX2_FRAME_FD",value,1);
    auto* seq=(uint64_t*)mmap(nullptr,bytes,PROT_READ,MAP_SHARED,fd,0);
    assert(seq!=MAP_FAILED);
    GSTexture tex;
    for(int i=1;i<=4;i++){tex.tag=i;OwnerPublishFrame(&tex);}
    assert(*seq==0);
    if(argc>1){assert(owner_shared==MAP_FAILED);puts("PASS invalid mailbox");return 0;}
    assert(owner_stats.ring_full==1);
    owner_slots[1].download->done=owner_slots[2].download->done=true;
    tex.tag=5;OwnerPublishFrame(&tex);
    assert(*seq==2 && owner_published_serial==3);
    auto* pixels=(const u32*)(seq+8);
    for(u32 i=0;i<W*H;i++)assert(pixels[i]==(0xff300000u|i));
    owner_slots[0].download->done=true;
    tex.tag=6;OwnerPublishFrame(&tex);
    assert(*seq==2 && owner_stats.stale==2);
    g_gs_device->flipped=true;
    owner_slots[1].download->done=true;
    OwnerPublishFrame(&tex);
    assert(*seq==4);
    for(u32 i=0;i<W*H;i++)assert(pixels[i]==(0xff500000u|((H-1-i/W)*W+i%W)));
    printf("PASS %u pixels incl flip and stale rejection\n",2*W*H);
}
