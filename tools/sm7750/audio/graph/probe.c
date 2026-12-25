/* Independent stereo markers for the first and final frames of a short UI cue. */
#include <errno.h>
#include <alsa/asoundlib.h>
#include <stdint.h>
#include <stdlib.h>
#include <stdio.h>
int main(int argc,char **argv){
    snd_pcm_t *p=NULL;
    if(argc!=3)return 2;
    int id=atoi(argv[1]), frames=atoi(argv[2]);
    if(id<1 || id>3 || frames<1 || frames>12000)return 2;
    int16_t samples[34560]={0};
    const int lead=getenv("TEST_PRIME")?960:0;
    /* Keep an actively clocked tail during the primed test, like the menu worker. */
    const int total=lead+frames+(lead?3840:0);
    for(int i=0;i<frames;++i){
        int v=id*3000+(i==0?900:i==frames-1?500:0);
        samples[2*lead+2*i]=(i/24%2?-v:v);
        samples[2*lead+2*i+1]=-samples[2*lead+2*i]/2;
    }
    if(snd_pcm_open(&p,"default",SND_PCM_STREAM_PLAYBACK,0)<0)return 3;
    if(snd_pcm_set_params(p,SND_PCM_FORMAT_S16_LE,SND_PCM_ACCESS_RW_INTERLEAVED,2,48000,1,lead?60000:30000)<0)return 4;
    int retried=0;
    for(int pos=0;pos<total;){
        int count=total-pos>480?480:total-pos;
        snd_pcm_sframes_t n=snd_pcm_writei(p,samples+pos*2,count);
        if(n==-EPIPE && !retried){
            fprintf(stderr,"PCM underrun id=%d at=%d, preparing once\n",id,pos);
            retried=1;
            if(snd_pcm_prepare(p)==0)continue;
        }
        if(n<=0){fprintf(stderr,"PCM write failed id=%d at=%d rc=%ld\n",id,pos,(long)n);return 5;}
        pos+=n;
    }
    if(snd_pcm_drain(p)<0)return 6;
    return snd_pcm_close(p)<0?7:0;
}
