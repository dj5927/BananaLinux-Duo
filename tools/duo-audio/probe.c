#include <alsa/asoundlib.h>
#include <stdio.h>
#include <stdlib.h>
#include <stdint.h>
#include <time.h>
static long now_ms(void) {struct timespec t; clock_gettime(CLOCK_MONOTONIC,&t);return t.tv_sec*1000+t.tv_nsec/1000000;}
int main(int argc,char **argv){
 snd_pcm_t *p=NULL;
 int16_t samples[1920];
 int id=argc>1?atoi(argv[1]):1;
 if(id<1||id>3)return 2;
 for(int i=0;i<960;i++)samples[2*i]=samples[2*i+1]=(i/24%2?1:-1)*id*3000;
 long start=now_ms();
 if(snd_pcm_open(&p,"default",SND_PCM_STREAM_PLAYBACK,0)<0)return 3;
 if(snd_pcm_set_params(p,SND_PCM_FORMAT_S16_LE,SND_PCM_ACCESS_RW_INTERLEAVED,2,48000,1,30000)<0)return 4;
 long ready=now_ms();
 for(int i=0;i<12;i++){
  long pos=0;
  while(pos<960){
   long n=snd_pcm_writei(p,samples+pos*2,960-pos);
   if(n<=0)return 5;
   pos+=n;
  }
 }
 if(snd_pcm_drain(p)<0)return 6;
 long end=now_ms();
 if(snd_pcm_close(p)<0)return 7;
 printf("id=%d setup=%ld stream=%ld close=%ld ms\n",id,ready-start,end-ready,now_ms()-end);
 return 0;
}
