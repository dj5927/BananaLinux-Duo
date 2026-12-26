#include <alsa/asoundlib.h>
#include <stdio.h>
#include <string.h>
#include <stdlib.h>
int main(int argc,char **argv){
    snd_config_t *top=NULL,*pcm=NULL,*node=NULL;
    long number;
    const char *type;
    if(argc!=4 || snd_config_load_string(&top,argv[1],0)<0)return 2;
    if(snd_config_search(top,"pcm.default",&pcm)<0 ||
       snd_config_search(pcm,"type",&node)<0 || snd_config_get_string(node,&type)<0 || strcmp(type,"hw")) return 3;
    const char *fields[]={"card","device"};
    for(int i=0;i<2;i++){
        if(snd_config_search(pcm,fields[i],&node)<0 || snd_config_get_integer(node,&number)<0 || number!=atoi(argv[i+2]))return 4;
    }
    snd_config_delete(top);
    puts("PASS ALSA hardware mapping");
    return 0;
}
