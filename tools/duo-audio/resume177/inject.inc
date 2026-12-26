static std::atomic<int> stage{},prepares{},invalid{},checks{};
static std::atomic<bool> suspended{};
extern "C" snd_pcm_state_t __wrap_snd_pcm_state(snd_pcm_t*) {
    if(stage==2)++checks;
    if(!suspended)return SND_PCM_STATE_RUNNING;
    return mode==2?SND_PCM_STATE_XRUN:mode==3?SND_PCM_STATE_DISCONNECTED:SND_PCM_STATE_SUSPENDED;
}
extern "C" int __real_snd_pcm_prepare(snd_pcm_t*);
extern "C" int __wrap_snd_pcm_prepare(snd_pcm_t* p){
    if(stage==2 && suspended){
        ++prepares;
        if(mode==5){
            stage=3;
            while(stage==3)std::this_thread::sleep_for(1ms);
        }
        suspended=false;
        if(mode==4)return -EIO;
    }
    return __real_snd_pcm_prepare(p);
}
extern "C" int __real_snd_pcm_close(snd_pcm_t*);
extern "C" int __wrap_snd_pcm_close(snd_pcm_t* p){
    suspended=false;
    return __real_snd_pcm_close(p);
}
