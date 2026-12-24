/* SPDX-License-Identifier: MIT */
/* Production event/volume callbacks, with no device or mixer I/O. */
#define main bananad_daemon_main
#include "../bananad.c"
#undef main
#include <assert.h>

static int calls, result_down, queried_fd, fail_query;
static char command[160];

FILE *__wrap_popen(const char *text, const char *mode)
{
	assert(!strcmp(mode,"r"));
	assert(!strncmp(text,"/usr/libexec/banana/volume ",27));
	snprintf(command,sizeof command,"%s",text);
	++calls;
	return NULL; /* no possible external command or OSD write */
}

int __wrap_ioctl(int fd, unsigned long request, ...)
{
	va_list args;
	va_start(args,request);
	unsigned long *bits = va_arg(args,unsigned long *);
	va_end(args);
	assert(request == EVIOCGKEY(_IOC_SIZE(request)));
	queried_fd = fd;
	if (fail_query) return -1;
	memset(bits,0,_IOC_SIZE(request));
	if (result_down) {
		int key = fd == 14 ? KEY_VOLUMEUP : KEY_VOLUMEDOWN;
		bits[key / (8*sizeof(long))] |= 1UL << (key % (8*sizeof(long)));
	}
	return 0;
}

static void event(int device,int type,int key,int value)
{
	struct input_event ev = { .type=type, .code=key, .value=value };
	handle(&ev,device);
}

int main(void)
{
	assert(duo_volume_source("gpio-keys",BUS_HOST,1,0)==KEY_VOLUMEUP);
	assert(duo_volume_source("pm8941_resin",0,0,1)==KEY_VOLUMEDOWN);
	assert(!duo_volume_source("pm8941_pwrkey",0,0,1));
	assert(!duo_volume_source("gpio-keys-lid",BUS_HOST,1,0));
	assert(!duo_volume_source("pm8941_resin",BUS_USB,0,1));
	assert(!duo_volume_source("USB pad",BUS_USB,1,1));

	duolite=1; sound_ready=1; cfg.volume_step=5;
	devfd[0]=14; devfd[1]=16;
	duo_volume_codes[0]=KEY_VOLUMEUP; duo_volume_codes[1]=KEY_VOLUMEDOWN;
	event(0,EV_KEY,KEY_VOLUMEUP,1);
	assert(calls==1 && strstr(command,"volume up 5"));
	event(0,EV_KEY,KEY_VOLUMEUP,2);
	event(0,EV_KEY,KEY_VOLUMEUP,1);
	assert(calls==1);
	result_down=1;
	double due = duo_volume_hold.due;
	duo_repeat_volume(due-0.001);
	assert(calls==1);
	duo_repeat_volume(due);
	assert(queried_fd==14 && calls==2 && strstr(command,"volume up 5"));
	duo_repeat_volume(due+1);
	assert(calls==3 && duo_volume_hold.due > due+1); // no catch-up burst
	event(0,EV_KEY,KEY_VOLUMEUP,0);
	assert(!duo_volume_hold.due);

	event(1,EV_KEY,KEY_VOLUMEDOWN,1);
	assert(calls==4 && strstr(command,"volume down 5"));
	fail_query=1;
	duo_repeat_volume(duo_volume_hold.due);
	assert(queried_fd==16 && calls==4 && !duo_volume_hold.due);
	fail_query=0;
	event(1,EV_KEY,KEY_VOLUMEDOWN,1);
	event(1,EV_SYN,SYN_DROPPED,0);
	event(1,EV_KEY,KEY_VOLUMEDOWN,1); // fragment of the overflowed report
	assert(calls==5 && !duo_volume_hold.due);
	event(1,EV_SYN,SYN_REPORT,0);

	/* Pressing F after a volume press cancels the existing gesture. */
	event(1,EV_KEY,KEY_VOLUMEDOWN,1);
	event(-1,EV_KEY,BTN_MODE,1);
	assert(calls==6 && !duo_volume_hold.due && fn_held);
	event(-1,EV_KEY,BTN_MODE,0);
	struct duo_volume_repeat chord = {0};
	assert(duo_volume_edge(&chord,14,KEY_VOLUMEUP,1,1,0.1)==1);
	assert(duo_volume_tick(&chord,chord.due,1,1)==1);
	assert(!duo_volume_tick(&chord,chord.due,1,0) && !chord.due);

	// An unrelated board still sends one step for the physical press only,
	// without ever starting the new timer (its old repeat path is intact).
	duolite=0;
	event(0,EV_KEY,KEY_VOLUMEUP,1);
	assert(calls==7 && !duo_volume_hold.due);
	puts("PASS native Duo volume hold, both directions, timing, stale fd/release/chord, legacy non-Duo");
	return 0;
}
