/* SPDX-License-Identifier: MIT */
/* Actual pinned target libasound parser only. No PCM/device is opened. */
#include <alsa/asoundlib.h>
#include <assert.h>
#include <ctype.h>
#include <stdio.h>
#include <string.h>
#include "../duolite-hardware.h"
static void value(snd_config_t *root,const char *key,const char *expected)
{
	snd_config_t *node=NULL;const char *s=NULL;
	assert(snd_config_search(root,key,&node)>=0&&snd_config_get_string(node,&s)>=0&&!strcmp(s,expected));
}
static void num(snd_config_t *root,const char *key,long expected)
{
	snd_config_t *node=NULL;long n=0;
	assert(snd_config_search(root,key,&node)>=0&&snd_config_get_integer(node,&n)>=0&&n==expected);
}
static void check(enum duo_output output,int shared,int eq)
{
	struct duo_route r={.card=3,.output=output,.headset=0,.eq=eq,.shared=shared};
	strcpy(r.bt_mac,"00:11:22:33:44:55");strcpy(r.bt_pcm,"fixture");
	char c[768],m[192];assert(!duo_format_route(&r,c,sizeof c,m,sizeof m));
	snd_config_t *cfg=NULL,*node=NULL;snd_input_t *input=NULL;
	assert(snd_config_top(&cfg)>=0&&snd_input_buffer_open(&input,c,strlen(c))>=0);
	assert(snd_config_load(cfg,input)>=0);
	int active=shared&&(output==DUO_SPEAKER||output==DUO_HEADPHONES);
	if(active){
		value(cfg,"pcm.banana_lite_shared.type","dmix");value(cfg,"pcm.banana_lite_shared.slave.format","S16_LE");
		value(cfg,"pcm.banana_lite_shared.slave.pcm",output==DUO_HEADPHONES?"hw:3,1":"hw:3,0");
		num(cfg,"pcm.banana_lite_shared.slave.channels",2);num(cfg,"pcm.banana_lite_shared.slave.rate",48000);
		num(cfg,"pcm.banana_lite_shared.slave.period_size",960);num(cfg,"pcm.banana_lite_shared.slave.buffer_size",2880);
		num(cfg,"pcm.banana_lite_shared.ipc_perm",0600);
		if(output==DUO_SPEAKER&&eq)
			value(cfg,"pcm.default.playback.pcm.slave.pcm.slave.pcm","banana_lite_shared");
		else value(cfg,"pcm.default.playback.pcm.slave.pcm","banana_lite_shared");
	}else assert(snd_config_search(cfg,"pcm.banana_lite_shared",&node)<0);
	snd_input_close(input);snd_config_delete(cfg);
}
int main(void)
{
	check(DUO_SPEAKER,1,0);check(DUO_SPEAKER,1,1);check(DUO_HEADPHONES,1,1);
	check(DUO_SPEAKER,0,1);check(DUO_HEADPHONES,0,0);check(DUO_HOLD,1,1);check(DUO_BLUEZ,1,1);check(DUO_NO_CARD,1,1);
	puts("PASS exact ALSA parser shared speaker/EQ/jack, stock direct/HOLD/Bluetooth/null route grammar");
}
