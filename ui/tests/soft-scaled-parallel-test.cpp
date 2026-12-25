// Exact software rendering comparison using synthetic opaque, alpha and mixed
// textures; animated size/phase, cache reuse/eviction, clipping and both panels.
#include "soft.h"
#include <cassert>
#include <chrono>
#include <cstdio>
#include <cstring>
#include <vector>
using namespace banana;
using rnds::Color;
using Tex=rnds::TexPtr;
static constexpr int W=1280,H=960,TW=1707;
static std::vector<Tex> textures(SoftBackend& b) {
    std::vector<Tex> out;
    for(int k=0;k<5;k++) {
        rnds::Bitmap a; a.w=196+k*13; a.h=124+k*11; a.alpha=k==3;
        a.px.resize(size_t(a.w)*a.h*(a.alpha?1:4));
        for(int y=0;y<a.h;y++)for(int x=0;x<a.w;x++){
            size_t i=size_t(y)*a.w+x;unsigned v=(x*17+y*31+k*43)&255;
            if(a.alpha)a.px[i]=v;
            else {a.px[i*4]=v;a.px[i*4+1]=(v*3+5)&255;a.px[i*4+2]=(v*7+11)&255;a.px[i*4+3]=k==0?255:((x+y)%7==0?0:v);}
        }
        out.push_back(b.upload(a,k!=4));
    }
    return out;
}
static void frame(SoftBackend& b,const std::vector<Tex>& t,int f) {
    for(int s=0;s<2;s++){
        int w=s?W:TW;
        b.beginScreen(s);
        b.fill(0,0,w,H,Color(.14f,.18f,.23f,1));
        b.draw(t[0],0,0,float(w),float(H),Color(.82f,.91f,.98f,1)); // scaled opaque backdrop
        float phase=(f%7)*.19f;
        b.pushClip(27.25f,41.75f,float(w)-60,850);
        for(int k=0;k<5;k++){
            // Same cache entry may be used by many concurrent tiles; different
            // vertical phases also exceed the two-row cache and exercise eviction.
            float x=35+k*(w-80)/5.f+phase;
            float y=85+(k%3)*169+(f%9)*.73f;
            float width=205+(k==f%5?42:0)+(f%4)*.61f;
            float height=160+(k%3)*23+(f%5)*.47f;
            b.draw(t[(k+s)%t.size()],x,y,width,height,Color(.91f,.79f,.83f,.93f));
            b.draw(t[1],x+19.5f,y+73.25f,width+23.5f,height+float(k%3)*14.5f,Color(1,.83f,.67f,.77f));
        }
        b.draw(t[3],35.25f+phase,745.5f,400.0f,100.0f,Color(.94f,.82f,.65f,.84f));
        b.draw(t[4],w-240.5f,180.25f,194.5f,125.75f,Color(1,1,1,.72f));
        b.popClip();
        b.endScreen();
    }
}
static uint64_t hash(SoftBackend& b){uint64_t h=1469598103934665603ull;for(int s=0;s<2;s++)for(size_t i=0;i<size_t(b.width(s))*H;i++){h^=b.pixels(s)[i];h*=1099511628211ull;}return h;}
static double draw(SoftBackend& b,const std::vector<Tex>& t,int f){auto a=std::chrono::steady_clock::now();frame(b,t,f);return std::chrono::duration<double,std::milli>(std::chrono::steady_clock::now()-a).count();}
int main(){
    SoftBackend legacy(W,H,TW);auto lt=textures(legacy);double l=0;
#ifndef BASELINE_BUILD
    SoftBackend fast(W,H,TW);fast.enableParallelScaled(true);auto ft=textures(fast);double p=0;
#endif
    constexpr int rounds=34;
    for(int i=0;i<rounds;i++){
        // Alternate repeat frames and >8 size/phase combinations; invalidate
        // through a view transition to exercise full redraw/background cache.
        int f=i%5==0?i-1:i;
        if(i==17)legacy.invalidate();
        l+=draw(legacy,lt,f);
#ifndef BASELINE_BUILD
        if(i==17)fast.invalidate();p+=draw(fast,ft,f);
        for(int s=0;s<2;s++){
            assert(!memcmp(legacy.pixels(s),fast.pixels(s),size_t(legacy.width(s))*H*4));
            auto a=legacy.takeDamage(s),b=fast.takeDamage(s);
            assert(a.x0==b.x0&&a.y0==b.y0&&a.x1==b.x1&&a.y1==b.y1);
        }
#endif
        printf("%02d %016llx\n",i,(unsigned long long)hash(legacy));
    }
    fprintf(stderr,"legacy %.2f ms/frame\n",l/rounds);
#ifndef BASELINE_BUILD
    fprintf(stderr,"parallel %.2f ms/frame (%.2fx); PASS all %d frames both entire canvases and damage bit-exact\n",p/rounds,l/p,rounds);
#endif
}
