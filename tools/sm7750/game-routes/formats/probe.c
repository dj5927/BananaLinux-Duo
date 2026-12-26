#include <dlfcn.h>
#include <stdbool.h>
#include <stdio.h>
struct info {const char *name,*version,*extensions;bool fullpath,block_extract;};
int main(int argc,char **argv){
 if(argc!=2)return 2;
 void *core=dlopen(argv[1],RTLD_NOW|RTLD_LOCAL);
 if(!core){fprintf(stderr,"%s\n",dlerror());return 3;}
 unsigned (*version)(void)=dlsym(core,"retro_api_version");
 void (*get)(struct info*)=dlsym(core,"retro_get_system_info");
 if(!version||!get||version()!=1)return 4;
 const char *required[]={"retro_init","retro_deinit","retro_load_game","retro_unload_game","retro_run","retro_set_environment","retro_get_system_av_info","retro_set_input_poll","retro_set_input_state","retro_set_audio_sample","retro_set_audio_sample_batch","retro_set_video_refresh",NULL};
 for(int i=0;required[i];i++)if(!dlsym(core,required[i])){fprintf(stderr,"missing %s\n",required[i]);return 5;}
 struct info meta={0};get(&meta);
 if(!meta.name||!meta.extensions)return 6;
 printf("%s\t%s\t%d\t%d\n",meta.name,meta.extensions,meta.fullpath,meta.block_extract);
 return 0;
}
