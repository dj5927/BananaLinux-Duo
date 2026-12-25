/* SPDX-License-Identifier: MIT */
/* Compile the real daemon implementation, with all fixture paths redirected. */
#define main bananad_main
#include "../bananad.c"
#undef main
#include <assert.h>

static const char *root;
static const char *redirect(const char *path, char *buf, size_t cap)
{
	int n = snprintf(buf, cap, "%s%s", root, path);
	assert(n > 0 && (size_t)n < cap && path[0] == '/');
	return buf;
}

FILE *__real_fopen(const char *, const char *);
FILE *__wrap_fopen(const char *p, const char *m)
{ char q[1024]; return __real_fopen(redirect(p,q,sizeof q),m); }
DIR *__real_opendir(const char *);
DIR *__wrap_opendir(const char *p)
{ char q[1024]; return __real_opendir(redirect(p,q,sizeof q)); }
int __real_open(const char *, int, ...);
int __wrap_open(const char *p, int flags, ...)
{
	char q[1024];
	if (flags & O_CREAT) {
		va_list args; va_start(args, flags); int mode=va_arg(args, int); va_end(args);
		return __real_open(redirect(p,q,sizeof q),flags,mode);
	}
	return __real_open(redirect(p,q,sizeof q),flags);
}
int __real_rename(const char *, const char *);
int __wrap_rename(const char *a, const char *b)
{ char aa[1024],bb[1024]; return __real_rename(redirect(a,aa,sizeof aa),redirect(b,bb,sizeof bb)); }
int __real_access(const char *, int);
int __wrap_access(const char *p, int mode)
{ char q[1024]; return __real_access(redirect(p,q,sizeof q),mode); }
int __real_unlink(const char *);
int __wrap_unlink(const char *p)
{ char q[1024]; return __real_unlink(redirect(p,q,sizeof q)); }
int __real_lstat(const char *, struct stat *);
int __wrap_lstat(const char *p, struct stat *st)
{ char q[1024]; return __real_lstat(redirect(p,q,sizeof q),st); }

static void fixture(const char *path, const char *s)
{
	FILE *f = fopen(path, "w");
	assert(f && fputs(s,f) >= 0 && fclose(f) == 0);
}

static int route_has(const char *needle)
{
	/* read_str reads one line, so check the entire temporary file. */
	FILE *f=fopen("/run/banana/asound.conf","r");
	char full[768];
	if (!f) return 0;
	const size_t n=fread(full,1,sizeof(full)-1,f);
	fclose(f); full[n]=0;
	return strstr(full,needle)!=NULL;
}

static void poll_until(enum duo_output target, int must_be_ready)
{
	double stop = mono() + 5.0;
	while (mono() < stop) {
		duo_audio_poll(mono());
		if (duo_audio_published && duo_active.output == target && sound_ready == must_be_ready && !duo_audio_pid) return;
		usleep(10000);
	}
	assert(!"route transaction did not settle");
}

int main(int argc, char **argv)
{
	assert(argc == 2); root=argv[1];
	fixture("/fixture.conf","fan_profile = high\nled_mode = off\nrumble = no\n");
	load_conf("/fixture.conf");
	assert(!duolite && duo_fan_floor(duo_fan_profile) == 0 && duo_rumble_enabled);
	assert(!strcmp(BL[0],"backlight1") && !strcmp(BL[1],"backlight0"));
	duo_board_controls(mono()); // must not touch the fake Duo paths on RG DS
	char value[64];
	read_str("/sys/class/hwmon/hwmon0/pwm1_floor",value,sizeof value);
	assert(!strcmp(value,"original"));
	duolite=1;
	load_conf("/fixture.conf"); duo_board_controls(mono());
	read_str("/sys/class/hwmon/hwmon0/pwm1_floor",value,sizeof value);
	assert(!strcmp(value,"40"));
	read_str("/sys/class/hwmon/hwmon0/pwm1",value,sizeof value);
	assert(!strcmp(value,"do not change"));
	read_str("/sys/bus/i2c/drivers/aw86927-haptics/3-005a/rumble_enabled",value,sizeof value);
	assert(!strcmp(value,"0"));
	puts("PASS board-gated RG DS behavior, Duo fan floor, no raw PWM, motor switch");

	fixture("/proc/asound/cards"," 0 [rockchip       ]: some other card\n");
	poll_until(DUO_NO_CARD,0);
	assert(route_has("playback.pcm \"null\""));
	fixture("/proc/asound/cards"," 0 [rockchip       ]: some other card\n 3 [RetroidPocketDu]: RetroidPocketDuoLite\n");
	duo_audio_request();
	const double start=mono();
	duo_audio_poll(mono());
	assert(mono()-start < 0.100 && duo_audio_pid > 0 && !sound_ready && route_has("playback.pcm \"null\""));
	// Route changed after the worker started; the old speaker target cannot
	// replace the safe neutral config while the new Hold worker takes over.
	fixture("/run/banana/bt/hold","");
	duo_audio_request();
	while (duo_audio_pid && duo_in_flight.output == DUO_SPEAKER) {
		assert(mono()-start < 3.0);
		duo_audio_poll(mono());
		assert(duo_active.output == DUO_NO_CARD && !sound_ready);
		usleep(10000);
	}
	poll_until(DUO_HOLD,1);
	assert(route_has("hw:3,0") && route_has("hw:3,2") && route_has("channels 1 rate 48000"));
	read_str("/run/banana/mixer", value, sizeof value);
	assert(!strcmp(value,"none muted"));
	puts("PASS late card, non-blocking helper, no stale speaker publish, clocked muted hold");

	unlink("/run/banana/bt/hold");
	fixture("/force-ucm-failure","");
	duo_audio_request(); duo_audio_poll(mono());
	while (duo_audio_pid) {
		duo_audio_poll(mono());
		assert(duo_active.output == DUO_NO_CARD && !sound_ready);
		usleep(10000);
	}
	assert(route_has("playback.pcm \"null\""));
	unlink("/force-ucm-failure");
	duo_audio_request();
	poll_until(DUO_SPEAKER,1);
	assert(route_has("hw:3,0") && route_has("hw:3,2"));
	read_str("/run/banana/mixer",value,sizeof value);
	assert(!strcmp(value,"3 PCM"));
	puts("PASS UCM failure cannot publish route; later success recovers the speaker");

	struct duo_route route = { .card=3, .output=DUO_HEADPHONES, .headset=1, .eq=1 };
	char mixer[192], conf[768];
	assert(!duo_format_route(&route,conf,sizeof conf,mixer,sizeof mixer));
	assert(strstr(conf,"hw:3,1") && strstr(conf,"hw:3,2") && !strstr(conf,"banana_eq") && !strcmp(mixer,"3 HP\n"));
	puts("PASS headset playback PCM1 and mono capture PCM2; speaker EQ not applied to jack");

	fixture("/force-ucm-hang","");
	fixture("/run/banana/bt/hold","");
	duo_audio_request(); duo_audio_poll(mono());
	assert(duo_audio_pid > 0 && duo_active.output == DUO_NO_CARD);
	duo_audio_poll(duo_audio_deadline + 0.01);
	const double stop = mono() + 2.0;
	while (duo_audio_pid && mono() < stop) { duo_audio_poll(mono()); usleep(10000); }
	assert(duo_audio_pid == 0 && !sound_ready && route_has("playback.pcm \"null\""));
	puts("PASS hung UCM process group terminated without publishing the proposed route");
	unlink("/force-ucm-hang");
	unlink("/run/banana/bt/hold");
	fixture("/etc/banana/board","duolite\n");
	fixture("/etc/banana/owner-local-test-only","duolite-owner-local-sd-test-not-ota-v1.0\n");
	fixture("/etc/banana/duolite-owner-shared-audio-test","duolite-shared-audio-owner-test-v1\n");
	assert(duo_shared_allowed());
	struct duo_route shared=duo_audio_target();
	assert(shared.shared&&(shared.output==DUO_SPEAKER||shared.output==DUO_HEADPHONES));
	assert(!duo_publish_audio(&shared));
	assert(route_has("pcm.banana_lite_shared { type dmix")&&route_has("period_size 960 buffer_size 2880"));
	char reservation[64];snprintf(reservation,sizeof reservation,"%d 1\n",(int)getpid());
	fixture(DUO_SHARED_OWNER,reservation);
	fixture(DUO_SHARED_EXCLUSIVE,"");
	duo_audio_due=mono();duo_audio_poll(mono());
	assert(duo_active.shared&&!duo_audio_pid&&duo_shared_exists(DUO_SHARED_QUIESCE));
	unlink(DUO_SHARED_OWNER);duo_audio_poll(mono()+0.1);
	assert(!duo_active.shared&&!duo_audio_pid&&!duo_shared_exists(DUO_SHARED_QUIESCE)&&!route_has("banana_lite_shared"));
	unlink(DUO_SHARED_EXCLUSIVE);
	duo_audio_poll(mono()+0.2);
	assert(duo_active.shared&&!duo_audio_pid&&route_has("banana_lite_shared"));
	fixture(DUO_SHARED_OWNER,"2147483647 1\n");
	assert(!duo_shared_owner()&&!duo_shared_exists(DUO_SHARED_OWNER));
	char game[32];snprintf(game,sizeof game,"%d\n",(int)getpid());
	fixture("/run/banana/game.pid",game);
	fixture(DUO_SHARED_EXCLUSIVE,"");duo_audio_poll(mono()+0.3);
	assert(!duo_active.shared&&duo_shared_defer_guest==getpid());
	unlink(DUO_SHARED_EXCLUSIVE);duo_audio_poll(mono()+0.4);
	assert(!duo_active.shared&&duo_shared_defer_guest==getpid());
	unlink("/run/banana/game.pid");duo_audio_poll(mono()+0.5);
	assert(duo_active.shared&&!duo_shared_defer_guest&&!duo_audio_pid);
	puts("PASS active guest route defers shared ownership until exact guest reap");
	fixture(DUO_SHARED_REFUSED,"");duo_audio_poll(mono()+0.6);
	assert(!duo_active.shared&&!duo_audio_pid&&!route_has("banana_lite_shared"));
	fixture("/etc/banana/update-enabled","");assert(!duo_shared_allowed());
	puts("PASS private shared route quiesce blocks live reservation, exclusive/failure direct fallback without UCM, OTA denied");
	return 0;
}
