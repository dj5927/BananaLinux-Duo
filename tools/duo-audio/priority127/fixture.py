from pathlib import Path
src = Path(__file__).resolve().parent.parent/'wake103/fixture.cpp'
s = src.read_text()
s = s.replace('static int mode;', '''static int mode;
static std::atomic<bool> blocked{}, submitted{};
static std::atomic<int> ahead{}, delay{-1};
using Clock=std::chrono::steady_clock;
static Clock::time_point request;
extern "C" int __wrap_snd_pcm_wait(snd_pcm_t*,int) {
    while(!submitted) std::this_thread::sleep_for(1ms);
    return 1;
}''')
s = s.replace('    if(!cue) {', '''    if(mode>=7 && !cue && !attempts) {
        if(mode>=10 && n==960)return n;
        if(!blocked.exchange(true)) {
            while(!submitted)std::this_thread::sleep_for(1ms);
            if(mode==9)return n/2;
            return mode==8 || mode==11 ? 0 : -EAGAIN;
        }
        ++ahead;
        // Model one additional 10 ms period before the next free buffer.
        std::this_thread::sleep_for(10ms);
    }
    if(!cue) {''')
s = s.replace('int index=++attempts;', '''int index=++attempts;
    if(mode>=7 && index==1)delay=std::chrono::duration_cast<std::chrono::milliseconds>(Clock::now()-request).count();''')
a=s.index('    s.prime();')
b=s.index('    s.release(false);',a)
s=s[:a]+'''    s.prime();
    for(int i=0;!blocked && i<500;i++)std::this_thread::sleep_for(2ms);
    if(!blocked)return 2;
    request=Clock::now();
    s.play("scroll");
    submitted=true;
    for(int i=0;accepted!=1679 && i<500;i++)std::this_thread::sleep_for(2ms);
    std::printf("ahead=%d delay=%d\\n",ahead.load(),delay.load());
'''+s[b:]
Path('priority.cpp').write_text(s)
