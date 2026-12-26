static std::atomic<bool> inside{},proceed{};
extern "C" int __real_snd_pcm_set_params(snd_pcm_t*,snd_pcm_format_t,snd_pcm_access_t,unsigned,unsigned,int,unsigned);
extern "C" int __wrap_snd_pcm_set_params(snd_pcm_t *p,snd_pcm_format_t f,snd_pcm_access_t a,unsigned channels,unsigned rate,int resample,unsigned latency){
    int rc=__real_snd_pcm_set_params(p,f,a,channels,rate,resample,latency);
    inside=true;
    while(!proceed)std::this_thread::sleep_for(1ms);
    return rc;
}
