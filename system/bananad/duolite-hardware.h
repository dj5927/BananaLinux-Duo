/* SPDX-License-Identifier: MIT */
#ifndef BANANA_DUOLITE_HARDWARE_H
#define BANANA_DUOLITE_HARDWARE_H

/* Narrow hardware descriptors shared by bananad and the host fixtures. */
enum duo_output { DUO_NO_CARD, DUO_SPEAKER, DUO_HEADPHONES, DUO_HOLD, DUO_BLUEZ };
struct duo_route {
	int card;
	enum duo_output output;
	int headset, eq;
	char bt_mac[18], bt_pcm[160];
};

static int duo_find_card(FILE *file)
{
	char line[256];
	while (file && fgets(line, sizeof line, file)) {
		int card = -1;
		char id[32];
		if (sscanf(line, " %d [%31[^]]", &card, id) != 2 || card < 0 || card > 255) continue;
		for (char *p = id; *p; ++p) {
			if (*p == ' ') { *p = 0; break; }
			*p = (char)tolower((unsigned char)*p);
		}
		/* Linux ALSA card ID is 15 bytes; older kernels may retain the full banner. */
		if (!strcmp(id, "retroidpocketdu") || !strcmp(id, "retroidpocketduolite")) return card;
	}
	return -1;
}

static int duo_select_route(const struct duo_route *a, const struct duo_route *b)
{
	return a->card == b->card && a->output == b->output && a->headset == b->headset && a->eq == b->eq &&
		!strcmp(a->bt_mac, b->bt_mac) && !strcmp(a->bt_pcm, b->bt_pcm);
}

static const char duo_eq_library[] = "/usr/lib/alsa-lib/libasound_module_pcm_banana_eq.so";

static int duo_format_route(const struct duo_route *r, char *conf, size_t clen, char *mixer, size_t mlen)
{
	char playback[256], capture[144];
	int ctl = r->output != DUO_NO_CARD && r->card >= 0 && r->card <= 255;
	int eq = ctl && r->eq && r->output == DUO_SPEAKER;
	if (!ctl) {
		snprintf(playback, sizeof playback, "\"null\"");
		snprintf(capture, sizeof capture, "\"null\"");
	} else {
		const int pcm = r->output == DUO_HEADPHONES ? 1 : 0;
		if (r->output == DUO_BLUEZ)
			snprintf(playback, sizeof playback, "{ type plug slave.pcm { type bluealsa device \"%s\" profile \"a2dp\" } }", r->bt_mac);
		else if (eq)
			snprintf(playback, sizeof playback, "{ type plug slave { pcm { type banana_eq slave.pcm \"hw:%d,%d\" } format S16_LE channels 2 rate 48000 } }", r->card, pcm);
		else
			snprintf(playback, sizeof playback, "{ type plug slave { pcm \"hw:%d,%d\" format S16_LE channels 2 rate 48000 } }", r->card, pcm);
		snprintf(capture, sizeof capture, "{ type plug route_policy copy slave { pcm \"hw:%d,2\" format S16_LE channels 1 rate 48000 } }", r->card);
	}
	int n = snprintf(conf, clen, "%s%s%s"
		"pcm.!default { type asym playback.pcm %s capture.pcm %s }\n",
		eq ? "pcm_type.banana_eq { lib \"" : "", eq ? duo_eq_library : "", eq ? "\" }\n" : "", playback, capture);
	if (n < 0 || (size_t)n >= clen) return -1;
	if (ctl) {
		int m = snprintf(conf + n, clen - n, "ctl.!default { type hw card %d }\n", r->card);
		if (m < 0 || (size_t)m >= clen - n) return -1;
	}
	if (!ctl || r->output == DUO_HOLD) n = snprintf(mixer, mlen, "none muted\n");
	else if (r->output == DUO_BLUEZ) n = snprintf(mixer, mlen, "bluealsa %s\n", r->bt_pcm);
	else n = snprintf(mixer, mlen, "%d %s\n", r->card, r->output == DUO_HEADPHONES ? "HP" : "PCM");
	return n < 0 || (size_t)n >= mlen ? -1 : 0;
}

static int duo_fan_floor(const char *profile)
{
	return !strcmp(profile, "low") ? 32 : !strcmp(profile, "medium") ? 36 : !strcmp(profile, "high") ? 40 : 0;
}

#endif
