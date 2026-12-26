#include <initializer_list>
struct Counts {u64 reads=0,skips=0,overruns=0,frames=0;};
Counts simulate(int budget,int delay,int work){
    Counts c;
    guard=budget;
    for(int pal:{0,1})for(int fast:{0,1}){
        now=polls=0;
        yabsys={bool(pal),1000000u,pal?20000u:16666u};
        autoframeskipenab=1;
        VDP2SetFrameLimit(fast?2:0);
        int hz=(pal?50:60)<<fast;
        u64 frame=1000000/hz;
        for(int i=0;i<4*hz;++i){
            if(i==2*hz){
                now+=30000000;
                BananaSaturnResumed();
                frameSkipAndLimit();
                assert(!skipnextframe && framecount==0 && !framestoskip);
            }
            u64 start=now;
            now+=work;
            late=(delay==9999)?(i%13==5?1800:40):delay;
            skipnextframe=framestoskip=0;
            frameSkipAndLimit();
            c.skips+=skipnextframe;
            c.overruns+=now-start>frame+1000;
            ++c.frames;
        }
        c.reads+=polls;
    }
    return c;
}
int main(){
    for(int work:{2000,8000,200000})for(int delay:{0,100,500,1000,1500,9999}){
        Counts a=simulate(1000,delay,work),b=simulate(250,delay,work);
        printf("work=%d delay=%d n=%llu polls=%llu/%llu skips=%llu/%llu over=%llu/%llu\n",
            work,delay,(unsigned long long)a.frames,(unsigned long long)a.reads,(unsigned long long)b.reads,
            (unsigned long long)a.skips,(unsigned long long)b.skips,(unsigned long long)a.overruns,(unsigned long long)b.overruns);
        if(work==200000)assert(a.reads==b.reads && a.skips==b.skips);
    }
}
