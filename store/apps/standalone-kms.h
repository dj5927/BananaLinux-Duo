#pragma once
// Linux KMS shim shared by Activity and Randomizer (not BananaUI's leased menu).
#include "../../ui/src/board.h"
#include "../../ui/src/panel_geometry.h"
#include "../../ui/src/scanout.h"
#include "../../ui/src/touch_geometry.h"
#include <cerrno>
#include <climits>
#include <cstdio>
#include <dirent.h>
#include <fcntl.h>
#include <sys/ioctl.h>
#include <sys/mman.h>
#include <unistd.h>

#define DRM_IOCTL_BASE 'd'
#define DRM_IO(nr) _IO(DRM_IOCTL_BASE, nr)
#define DRM_IOWR(nr, type) _IOWR(DRM_IOCTL_BASE, nr, type)
#define DRM_MODE_CONNECTED 1
#define DRM_MODE_TYPE_PREFERRED (1u << 3)
#define DRM_MODE_CONNECTOR_DSI 16
#define DRM_MODE_CONNECTOR_DisplayPort 10
#define DRM_MODE_CONNECTOR_VIRTUAL 15
#define DRM_MODE_CONNECTOR_eDP 14

struct drm_mode_modeinfo {
	uint32_t clock;
	uint16_t hdisplay, hsync_start, hsync_end, htotal, hskew;
	uint16_t vdisplay, vsync_start, vsync_end, vtotal, vscan;
	uint32_t vrefresh, flags, type;
	char name[32];
};
struct drm_mode_card_res {
	uint64_t fb_id_ptr, crtc_id_ptr, connector_id_ptr, encoder_id_ptr;
	uint32_t count_fbs, count_crtcs, count_connectors, count_encoders;
	uint32_t min_width, max_width, min_height, max_height;
};
struct drm_mode_get_connector {
	uint64_t encoders_ptr, modes_ptr, props_ptr, prop_values_ptr;
	uint32_t count_modes, count_props, count_encoders, encoder_id, connector_id;
	uint32_t connector_type, connector_type_id, connection, mm_width, mm_height, subpixel, pad;
};
struct drm_mode_get_encoder {
	uint32_t encoder_id, encoder_type, crtc_id, possible_crtcs, possible_clones;
};
struct drm_mode_crtc {
	uint64_t set_connectors_ptr;
	uint32_t count_connectors, crtc_id, fb_id, x, y, gamma_size, mode_valid;
	struct drm_mode_modeinfo mode;
};
struct drm_mode_create_dumb { uint32_t height, width, bpp, flags, handle, pitch; uint64_t size; };
struct drm_mode_map_dumb { uint32_t handle, pad; uint64_t offset; };
struct drm_mode_destroy_dumb { uint32_t handle; };
struct drm_mode_fb_cmd { uint32_t fb_id, width, height, pitch, bpp, depth, handle; };

#define DRM_IOCTL_SET_MASTER DRM_IO(0x1e)
#define DRM_IOCTL_DROP_MASTER DRM_IO(0x1f)
#define DRM_IOCTL_MODE_GETRESOURCES DRM_IOWR(0xA0, struct drm_mode_card_res)
#define DRM_IOCTL_MODE_GETCRTC DRM_IOWR(0xA1, struct drm_mode_crtc)
#define DRM_IOCTL_MODE_SETCRTC DRM_IOWR(0xA2, struct drm_mode_crtc)
#define DRM_IOCTL_MODE_GETENCODER DRM_IOWR(0xA6, struct drm_mode_get_encoder)
#define DRM_IOCTL_MODE_GETCONNECTOR DRM_IOWR(0xA7, struct drm_mode_get_connector)
#define DRM_IOCTL_MODE_ADDFB DRM_IOWR(0xAE, struct drm_mode_fb_cmd)
#define DRM_IOCTL_MODE_RMFB DRM_IOWR(0xAF, unsigned int)
#define DRM_IOCTL_MODE_CREATE_DUMB DRM_IOWR(0xB2, struct drm_mode_create_dumb)
#define DRM_IOCTL_MODE_MAP_DUMB DRM_IOWR(0xB3, struct drm_mode_map_dumb)
#define DRM_IOCTL_MODE_DESTROY_DUMB DRM_IOWR(0xB4, struct drm_mode_destroy_dumb)

namespace banana {

enum class Key { UP, DOWN, LEFT, RIGHT, A, B, X, Y, L, R, SELECT, START, UNKNOWN };

struct InputEvent {
	enum Type { PRESS, RELEASE, TOUCH_UP } type;
	Key key = Key::UNKNOWN;
	int screen = 1;
	int x = 0, y = 0;
};

static int drm_ioctl(int fd, unsigned long req, void *arg)
{
	int ret;
	do {
		ret = ioctl(fd, req, arg);
	} while (ret == -1 && (errno == EINTR || errno == EAGAIN));
	return ret;
}

static const char *conn_str(uint32_t t)
{
	if (t == DRM_MODE_CONNECTOR_DSI) return "DSI";
	if (t == DRM_MODE_CONNECTOR_DisplayPort) return "DP";
	if (t == DRM_MODE_CONNECTOR_VIRTUAL) return "Virtual";
	if (t == DRM_MODE_CONNECTOR_eDP) return "eDP";
	return "Other";
}

class Display {
	struct Panel {
		uint32_t connector_id = 0, crtc_id = 0;
		struct drm_mode_modeinfo mode = {};
		struct drm_mode_crtc saved_crtc = {};
		bool has_saved = false, connected = false, presented = false;
		int w = 640, h = 480, front = 0;
		struct {
			uint32_t fb_id = 0, handle = 0, pitch = 0;
			uint64_t size = 0;
			uint32_t *map = nullptr;
		} bufs[2];
	} panels[2];
	int drm_fd = -1;
	bool lite = false;

	bool alloc_fb(Panel &p, int idx)
	{
		struct drm_mode_create_dumb creq = { (uint32_t)p.h, (uint32_t)p.w, 32, 0, 0, 0, 0 };
		if (drm_ioctl(drm_fd, DRM_IOCTL_MODE_CREATE_DUMB, &creq) < 0) return false;
		p.bufs[idx].handle = creq.handle;
		p.bufs[idx].pitch = creq.pitch;
		p.bufs[idx].size = creq.size;
		if (creq.pitch < (size_t)p.w * sizeof(uint32_t) || creq.pitch % sizeof(uint32_t) ||
		    creq.size < (uint64_t)creq.pitch * p.h || creq.size > SIZE_MAX) return false;
		struct drm_mode_fb_cmd fbcmd = { 0, (uint32_t)p.w, (uint32_t)p.h, creq.pitch, 32, 24, creq.handle };
		if (drm_ioctl(drm_fd, DRM_IOCTL_MODE_ADDFB, &fbcmd) < 0) return false;
		p.bufs[idx].fb_id = fbcmd.fb_id;
		struct drm_mode_map_dumb mreq = { creq.handle, 0, 0 };
		if (drm_ioctl(drm_fd, DRM_IOCTL_MODE_MAP_DUMB, &mreq) < 0) return false;
		p.bufs[idx].map = (uint32_t *)mmap(0, creq.size, PROT_READ | PROT_WRITE, MAP_SHARED, drm_fd, mreq.offset);
		if (p.bufs[idx].map == MAP_FAILED) {
			p.bufs[idx].map = nullptr;
			return false;
		}
		memset(p.bufs[idx].map, 0, creq.size);
		return true;
	}

public:
	~Display()
	{
		if (drm_fd < 0) return;
		for (int p = 0; p < 2; ++p) {
			if (panels[p].has_saved && panels[p].presented) {
				auto &saved = panels[p].saved_crtc;
				saved.set_connectors_ptr = saved.mode_valid ? (uintptr_t)&panels[p].connector_id : 0;
				saved.count_connectors = saved.mode_valid ? 1 : 0;
				drm_ioctl(drm_fd, DRM_IOCTL_MODE_SETCRTC, &panels[p].saved_crtc);
			}
			for (int b = 0; b < 2; ++b) {
				if (panels[p].bufs[b].map) munmap(panels[p].bufs[b].map, panels[p].bufs[b].size);
				if (panels[p].bufs[b].fb_id) drm_ioctl(drm_fd, DRM_IOCTL_MODE_RMFB, &panels[p].bufs[b].fb_id);
				if (panels[p].bufs[b].handle) {
					struct drm_mode_destroy_dumb d = { panels[p].bufs[b].handle };
					drm_ioctl(drm_fd, DRM_IOCTL_MODE_DESTROY_DUMB, &d);
				}
			}
		}
		drm_ioctl(drm_fd, DRM_IOCTL_DROP_MASTER, nullptr);
		close(drm_fd);
	}

	bool open(const std::string &want_top, std::string &error)
	{
		drm_fd = ::open("/dev/dri/card0", O_RDWR | O_CLOEXEC);
		if (drm_fd < 0) {
			error = "Cannot open /dev/dri/card0";
			return false;
		}
		lite = detectBoard() == "duolite";
		if (drm_ioctl(drm_fd, DRM_IOCTL_SET_MASTER, nullptr) < 0 && lite) {
			error = "Cannot acquire DRM master for Duo Lite apps";
			return false;
		}

		struct drm_mode_card_res res = {};
		if (drm_ioctl(drm_fd, DRM_IOCTL_MODE_GETRESOURCES, &res) < 0) {
			error = "DRM GETRESOURCES failed";
			return false;
		}
		std::vector<uint32_t> conn_ids(res.count_connectors), crtc_ids(res.count_crtcs),
			fb_ids(res.count_fbs), enc_ids(res.count_encoders);
		res.connector_id_ptr = (uintptr_t)conn_ids.data();
		res.crtc_id_ptr = (uintptr_t)crtc_ids.data();
		res.fb_id_ptr = (uintptr_t)fb_ids.data();
		res.encoder_id_ptr = (uintptr_t)enc_ids.data();
		if (drm_ioctl(drm_fd, DRM_IOCTL_MODE_GETRESOURCES, &res) < 0) {
			error = "DRM GETRESOURCES 2 failed";
			return false;
		}

		uint32_t used_crtcs = 0;
		for (uint32_t i = 0; i < res.count_connectors; ++i) {
			struct drm_mode_get_connector conn = {};
			conn.connector_id = conn_ids[i];
			if (drm_ioctl(drm_fd, DRM_IOCTL_MODE_GETCONNECTOR, &conn) < 0) continue;
			if (conn.connection != DRM_MODE_CONNECTED || conn.count_modes == 0) continue;

			std::vector<struct drm_mode_modeinfo> modes(conn.count_modes);
			std::vector<uint32_t> c_encs(conn.count_encoders), props(conn.count_props);
			std::vector<uint64_t> pvals(conn.count_props);
			conn.modes_ptr = (uintptr_t)modes.data();
			conn.encoders_ptr = (uintptr_t)c_encs.data();
			conn.props_ptr = (uintptr_t)props.data();
			conn.prop_values_ptr = (uintptr_t)pvals.data();
			if (drm_ioctl(drm_fd, DRM_IOCTL_MODE_GETCONNECTOR, &conn) < 0) continue;

			char cname[32];
			snprintf(cname, sizeof(cname), "%s-%u", conn_str(conn.connector_type), conn.connector_type_id);
			Panel *target = nullptr;
			int mode = 0;
			if (lite) {
				const int panel = !strcmp(cname, "DSI-1") ? 0 : (!strcmp(cname, "DP-1") ? 1 : -1);
				if (panel < 0 || panels[panel].connected) continue;
				target = &panels[panel];
				// Match the same electrical modes as BananaUI. A secondary
				// connector or incompatible mode must not be picked as fallback.
				const int w = panel == 0 ? 1080 : 1280, h = panel == 0 ? 1920 : 960;
				const auto match = [w,h](const auto &m) { return m.hdisplay == w && m.vdisplay == h; };
				auto exact = std::find_if(modes.begin(), modes.end(), [&](const auto &m) {
					return match(m) && (m.type & DRM_MODE_TYPE_PREFERRED);
				});
				if (exact == modes.end()) exact = std::find_if(modes.begin(), modes.end(), match);
				if (exact == modes.end()) continue;
				mode = (int)(exact - modes.begin());
			} else if (want_top == cname && !panels[0].connected) target = &panels[0];
			else if (!panels[1].connected) target = &panels[1];
			else if (!panels[0].connected) target = &panels[0];
			if (!target) continue;

			target->connector_id = conn.connector_id;
			target->mode = modes[mode];
			target->w = modes[mode].hdisplay;
			target->h = modes[mode].vdisplay;

			uint32_t crtc_id = 0;
			if (conn.encoder_id) {
				struct drm_mode_get_encoder enc = {};
				enc.encoder_id = conn.encoder_id;
				if (drm_ioctl(drm_fd, DRM_IOCTL_MODE_GETENCODER, &enc) == 0) crtc_id = enc.crtc_id;
			}
			for (uint32_t e = 0; e < conn.count_encoders && !crtc_id; ++e) {
				struct drm_mode_get_encoder enc = {};
				enc.encoder_id = c_encs[e];
				if (drm_ioctl(drm_fd, DRM_IOCTL_MODE_GETENCODER, &enc) < 0) continue;
				for (uint32_t c = 0; c < res.count_crtcs; ++c) {
					if (c < 32 && (enc.possible_crtcs & (1u << c)) && !(used_crtcs & (1u << c))) {
						crtc_id = crtc_ids[c];
						used_crtcs |= (1u << c);
						break;
					}
				}
			}
			if (crtc_id) {
				const auto crtc = std::find(crtc_ids.begin(), crtc_ids.end(), crtc_id);
				if (crtc != crtc_ids.end() && crtc - crtc_ids.begin() < 32)
					used_crtcs |= 1u << (crtc - crtc_ids.begin());
				target->crtc_id = crtc_id;
				target->saved_crtc.crtc_id = crtc_id;
				if (drm_ioctl(drm_fd, DRM_IOCTL_MODE_GETCRTC, &target->saved_crtc) == 0) {
					target->has_saved = true;
					const auto &active = target->saved_crtc.mode;
					if (lite && target->saved_crtc.mode_valid && active.hdisplay == target->w && active.vdisplay == target->h)
						target->mode = active; // keep the already selected refresh if available
				}
				if (alloc_fb(*target, 0) && alloc_fb(*target, 1)) target->connected = true;
			}
		}
		if (lite && (!panels[0].connected || !panels[1].connected || panels[0].crtc_id == panels[1].crtc_id)) {
			error = "Duo Lite apps require native DSI-1 1080x1920 and DP-1 1280x960";
			return false;
		}
		if (!panels[0].connected && panels[1].connected) std::swap(panels[0], panels[1]);
		if (!panels[0].connected) {
			error = "No connected DRM panel";
			return false;
		}
		return true;
	}

	// Both app layouts are authored on a 640x480 grid. On the Lite use
	// the lower panel's 4:3 canvas; fit/rotate it into the wider top mode.
	int width() const { return panels[lite ? 1 : 0].w; }
	int height() const { return panels[lite ? 1 : 0].h; }
	bool lowerTouchOnly() const { return lite; }

	void present(const uint32_t *screens[2])
	{
		for (int i = 0; i < 2; ++i) {
			Panel &p = panels[i];
			if (!p.connected || !screens[i]) continue;
			auto &buffer = p.bufs[p.front];
			auto *dst = reinterpret_cast<uint8_t *>(buffer.map);
			const int rotation = lite && i == 0 ? 270 : 0;
			const PanelGeometry geometry{p.w, p.h, rotation};
			if (!geometry.rotation && p.w == width() && p.h == height()) {
				const size_t row = (size_t)p.w * sizeof(uint32_t);
				for (int y = 0; y < p.h; ++y)
					memcpy(dst + y * (size_t)buffer.pitch, screens[i] + (size_t)y * p.w, row);
			} else {
				fitScanout(dst, buffer.pitch, p.w, p.h, rotation, screens[i], width(), height());
			}
			struct drm_mode_crtc setc = {};
			setc.crtc_id = p.crtc_id;
			setc.fb_id = p.bufs[p.front].fb_id;
			setc.set_connectors_ptr = (uintptr_t)&p.connector_id;
			setc.count_connectors = 1;
			setc.mode = p.mode;
			setc.mode_valid = 1;
			if (drm_ioctl(drm_fd, DRM_IOCTL_MODE_SETCRTC, &setc) == 0) {
				p.front ^= 1;
				p.presented = true;
			} else {
				fprintf(stderr, "standalone DRM: SETCRTC panel %d failed: %s\n", i, strerror(errno));
			}
		}
	}
};

inline bool standaloneLowerTouch(const char *event)
{
	char path[PATH_MAX];
	const std::string node = std::string("/sys/class/input/") + event + "/device";
	return realpath(node.c_str(), path) && touchPanel(path, "4c80000.i2c", "4a88000.i2c") == 1;
}

} // namespace banana
