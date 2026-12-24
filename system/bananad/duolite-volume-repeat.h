/* SPDX-License-Identifier: MIT */
#ifndef BANANA_DUOLITE_VOLUME_REPEAT_H
#define BANANA_DUOLITE_VOLUME_REPEAT_H
#include <linux/input.h>
#include <string.h>

#define DUO_VOLUME_HOLD 0.330
#define DUO_VOLUME_REPEAT 0.100

struct duo_volume_repeat {
	int fd, key, direction, brightness;
	double due;
};

static int duo_volume_source(const char *name, unsigned bus, int has_up, int has_down)
{
	/* Duo Lite DTS: PM6125 GPIO5 through gpio-keys; Down through
	 * the pm8941-resin driver (not the power-key input). */
	if (has_up && bus == BUS_HOST && !strcmp(name, "gpio-keys")) return KEY_VOLUMEUP;
	/* The upstream RESIN input leaves the bus field at zero. */
	if (has_down && (bus == 0 || bus == BUS_HOST) && !strcmp(name, "pm8941_resin")) return KEY_VOLUMEDOWN;
	return 0;
}

static void duo_volume_cancel(struct duo_volume_repeat *hold)
{
	hold->due = 0;
}

static int duo_volume_edge(struct duo_volume_repeat *hold, int fd, int key, int value, int brightness, double now)
{
	if (value == 0) {
		if (hold->due && fd == hold->fd && key == hold->key) duo_volume_cancel(hold);
		return 0;
	}
	/* Ignore kernel EV_KEY=2 and duplicate key-down on the same source. */
	if (value != 1 || (hold->due && fd == hold->fd && key == hold->key)) return 0;
	*hold = (struct duo_volume_repeat){fd, key, key == KEY_VOLUMEUP ? 1 : -1, brightness, now + DUO_VOLUME_HOLD};
	return hold->direction;
}

static int duo_volume_tick(struct duo_volume_repeat *hold, double now, int still_down, int brightness)
{
	if (!hold->due || now < hold->due) return 0;
	if (!still_down || hold->brightness != brightness) {
		duo_volume_cancel(hold);
		return 0;
	}
	/* No catch-up burst after a busy mixer, pause, or scheduler delay. */
	hold->due = now + DUO_VOLUME_REPEAT;
	return hold->direction;
}
#endif
