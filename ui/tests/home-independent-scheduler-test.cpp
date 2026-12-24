#include "kms.h" // exact prepared alpha.2 Damage type
#include "home_flip_scheduler.h"
#include <algorithm>
#include <cassert>
#include <cmath>
#include <cstdio>
#include <vector>
using S=HomeFlipScheduler<banana::Damage>;
constexpr banana::Damage full{0,0,5,1};
struct Test {
 S s;
 std::array<S::Plan,2> drm{};
 std::array<unsigned,2> commits{};
 std::array<unsigned,2> forcedErr{};
 std::array<std::array<unsigned,5>,2> canvas{};
 std::array<std::array<std::array<unsigned,5>,2>,2> pixels{};
 explicit Test(bool optIn):s(optIn) {}
 void stage(unsigned p,int x,unsigned pix) {
  canvas[p][x]=pix;
  s.stage(p,{x,0,x+1,1});
 }
 S::Result submit() {
  return s.present([&](const auto& q) {
   assert(q.back!=s.front(q.panel) && !s.pending(q.panel));
   for (int x=q.damage.x0;x<q.damage.x1;++x) pixels[q.panel][q.back][x]=canvas[q.panel][x];
  },[&](const auto& q) {
   assert(!drm[q.panel].ticket && !s.pending(q.panel));
   if (forcedErr[q.panel]) return (int)forcedErr[q.panel];
   drm[q.panel]=q; ++commits[q.panel]; return 0;
  });
 }
 bool done(unsigned p) {
  auto ticket=drm[p].ticket; if (!ticket) return false;
  drm[p]={}; return s.completed(p,ticket);
 }
};
int main() {
 Test t(true);
 t.stage(0,0,1); t.stage(1,0,1); assert(t.submit()==S::Result::queued);
 const auto oldTop=t.drm[0].ticket, lower=t.drm[1].ticket;
 assert(!t.s.completed(1,oldTop) && !t.s.completed(0,lower));
 assert(t.done(0));
 t.stage(1,1,2); t.stage(0,1,2); assert(t.submit()==S::Result::queued);
 assert(t.drm[1].ticket==lower && t.commits[0]==2);
 t.stage(1,2,3); t.stage(0,2,3); assert(t.done(0) && t.submit()==S::Result::queued);
 assert(t.drm[1].ticket==lower && t.commits[0]==3);
 assert(t.done(1) && t.submit()==S::Result::queued && t.done(1));
 assert((t.pixels[1][t.s.front(1)]==std::array<unsigned,5>{1,2,3,0,0}));
 assert(!t.s.completed(0,oldTop)); // duplicate never advances the newer ticket
 t.s.beginHandoff(); assert(!t.s.drained());
 assert(!t.s.resetAfterModeset(false,{0,0},{full,full}));
 assert(t.submit()==S::Result::requiresDrain && t.done(0) && t.s.drained());
 assert(t.s.resetAfterModeset(false,{0,1},{full,full}));
 assert(t.submit()==S::Result::queued && !t.s.completed(1,lower)); // previous epoch
 assert(t.submit()==S::Result::busy && t.done(1) && t.done(0));

 Test retry(true);
 retry.stage(0,0,1); retry.stage(1,0,1);
 retry.forcedErr[0]=EBUSY;
 assert(retry.submit()==S::Result::queued && !retry.s.pending(0) && retry.s.deferred(0));
 retry.forcedErr[0]=0;
 retry.stage(0,1,2); assert(retry.submit()==S::Result::queued && retry.done(0));
 assert(retry.pixels[0][retry.s.front(0)][0]==1 && retry.pixels[0][retry.s.front(0)][1]==2);
 retry.stage(0,2,3); retry.forcedErr[0]=EINVAL;
 assert(retry.submit()==S::Result::requiresDrain && retry.s.deferred(0) && !retry.s.drained());
 assert(retry.done(1) && retry.s.drained()); // no immediate fallback/modeset
 retry.forcedErr[0]=0;
 assert(retry.s.resetAfterModeset(false,{0,0},{full,full}));
 assert(retry.submit()==S::Result::queued);
 auto stale=retry.drm[0].ticket;
 assert(retry.s.resetAfterModeset(true,{0,0},{full,full},true));
 retry.drm={};
 assert(retry.submit()==S::Result::queued && !retry.s.completed(0,stale));

 // Discrete native render/event model in 1 ms steps; not hardware FPS.
 // The initial shifted vblank phase is fixed; some/every bottom event is late.
 auto measure=[](bool optIn,bool stalled) {
  Test v(optIn); int lastTop=0,maxTopGap=0,overlap=0;
  for(int ms=1;ms<=1000;++ms) {
   if(ms%17==1 && v.done(0)) {maxTopGap=std::max(maxTopGap,ms-lastTop);lastTop=ms;}
   if(ms%(stalled?34:17)==10) v.done(1);
   const auto before=v.commits;
   v.stage(0,ms%5,(unsigned)ms); v.stage(1,ms%5,(unsigned)ms);
   const bool lowerPending=v.s.pending(1);
   v.submit();
   if(lowerPending && before[0]!=v.commits[0]) ++overlap;
  }
  return std::array<unsigned,4>{v.commits[0],v.commits[1],(unsigned)maxTopGap,(unsigned)overlap};
 };
 const auto normalA=measure(false,false),normalB=measure(true,false);
 const auto lateA=measure(false,true),lateB=measure(true,true);
 assert(normalA[0]>=58 && normalB[0]>=58 && lateB[0]>lateA[0]);
 assert(lateA[3]==0 && lateB[3]>0 && lateB[2]<lateA[2]);
 printf("nominal shifted 17 ms synthetic, coupled/independent upper submissions %u/%u\n",normalA[0],normalB[0]);
 printf("lower events every 34 ms synthetic: coupled upper/lower %u/%u, top max gap %u ms; independent %u/%u, top max gap %u ms, upper submits over lower pending %u\n",lateA[0],lateA[1],lateA[2],lateB[0],lateB[1],lateB[2],lateB[3]);
 puts("PASS independent buffer ownership, merged latest damage, stale/wrong events, EBUSY/EINVAL, drain/reset");
}
