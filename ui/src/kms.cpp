#include <cinttypes>
#include "kms.h"
#include "retroid_display_profiles.h"
#include "kms_retry.h"
#include "scanout.h"
#include "plane-selection.h"
#include <algorithm>
#include <cerrno>
#include <cmath>
#include <chrono>
#include <cstdarg>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <dirent.h>
#include <fcntl.h>
#include <poll.h>
#include <sys/mman.h>
#include <unistd.h>
#include <vector>
#include <xf86drm.h>
#include <xf86drmMode.h>

namespace banana
{
	static_assert(sizeof(drmModeModeInfo) == 68, "mode size");
	static_assert(kAtomicAllowModeset == DRM_MODE_ATOMIC_ALLOW_MODESET, "the retry's flag is libdrm's");
	static_assert(kAtomicNonblock == DRM_MODE_ATOMIC_NONBLOCK, "the retry drops libdrm's nonblocking flag");

	// a display failure, on the menu's log (banana-ui's stderr: logs/banana-ui.log, or /dev/kmsg for rcS's
	// --panels-on); the prefix the other display lines here use
	static void displayLog(const char* fmt, ...) __attribute__((format(printf, 1, 2)));
	static void displayLog(const char* fmt, ...)
	{
		va_list ap;
		va_start(ap, fmt);
		fprintf(stderr, "banana-ui: display: ");
		vfprintf(stderr, fmt, ap);
		fputc('\n', stderr);
		va_end(ap);
	}

	// an errno for a libdrm call that returns -errno as well as setting errno
	static int errnoOf(int result) { return errno ? errno : (result < 0 ? -result : 0); }

	static void flipDone(int, unsigned, unsigned, unsigned, void* data)
	{
		int* pending = (int*)data;
		if (*pending > 0) (*pending)--;
	}

	// an object's property id by name (0: none)
	static uint32_t propId(int fd, uint32_t obj, uint32_t type, const char* name)
	{
		uint32_t id = 0;
		drmModeObjectProperties* props = drmModeObjectGetProperties(fd, obj, type);
		for (uint32_t i = 0; props && i < props->count_props && !id; i++)
			if (drmModePropertyRes* pr = drmModeGetProperty(fd, props->props[i]))
			{
				if (!strcmp(pr->name, name)) id = pr->prop_id;
				drmModeFreeProperty(pr);
			}
		drmModeFreeObjectProperties(props);
		return id;
	}

	// a CRTC's primary plane: the one its pictures are on now, else a primary one it can use (0: none)
	static uint32_t primaryPlane(int fd, uint32_t crtc, uint32_t reserved = 0)
	{
		drmSetClientCap(fd, DRM_CLIENT_CAP_UNIVERSAL_PLANES, 1);
		drmModeRes* res = drmModeGetResources(fd);
		drmModePlaneRes* pr = drmModeGetPlaneResources(fd);
		int idx = -1;
		for (int i = 0; res && i < res->count_crtcs; i++) if (res->crtcs[i] == crtc) idx = i;
		std::vector<PrimaryPlaneCandidate> candidates;
		for (uint32_t j = 0; pr && idx >= 0 && j < pr->count_planes; j++)
		{
			drmModePlane* pl = drmModeGetPlane(fd, pr->planes[j]);
			if (!pl) continue;
			bool primary = false;
			if (drmModeObjectProperties* pp = drmModeObjectGetProperties(fd, pl->plane_id, DRM_MODE_OBJECT_PLANE))
			{
				for (uint32_t k = 0; k < pp->count_props; k++)
					if (drmModePropertyRes* q = drmModeGetProperty(fd, pp->props[k]))
					{
						if (!strcmp(q->name, "type") && pp->prop_values[k] == DRM_PLANE_TYPE_PRIMARY) primary = true;
						drmModeFreeProperty(q);
					}
				drmModeFreeObjectProperties(pp);
			}
			candidates.push_back({ pl->plane_id, pl->possible_crtcs, pl->crtc_id, primary });
			drmModeFreePlane(pl);
		}
		if (pr) drmModeFreePlaneResources(pr);
		if (res) drmModeFreeResources(res);
		return selectPrimaryPlane(candidates, crtc, idx, reserved);
	}

	// a free overlay plane the CRTC can use (none in use by anything: fb 0), for the lease: the game's frontend draws
	// its pop-ups and FPS counter there over the game (BananaFront); 0 when there is none
	static uint32_t overlayPlane(int fd, uint32_t crtc)
	{
		drmModeRes* res = drmModeGetResources(fd);
		drmModePlaneRes* pr = drmModeGetPlaneResources(fd);
		int idx = -1;
		for (int i = 0; res && i < res->count_crtcs; i++) if (res->crtcs[i] == crtc) idx = i;
		uint32_t plane = 0;
		for (uint32_t j = 0; pr && idx >= 0 && j < pr->count_planes && !plane; j++)
		{
			drmModePlane* pl = drmModeGetPlane(fd, pr->planes[j]);
			if (!pl) continue;
			bool overlay = false;
			if (drmModeObjectProperties* pp = drmModeObjectGetProperties(fd, pl->plane_id, DRM_MODE_OBJECT_PLANE))
			{
				for (uint32_t k = 0; k < pp->count_props; k++)
					if (drmModePropertyRes* q = drmModeGetProperty(fd, pp->props[k]))
					{
						if (!strcmp(q->name, "type") && pp->prop_values[k] == DRM_PLANE_TYPE_OVERLAY) overlay = true;
						drmModeFreeProperty(q);
					}
				drmModeFreeObjectProperties(pp);
			}
			if (overlay && (pl->possible_crtcs & (1u << idx)) && !pl->fb_id) plane = pl->plane_id;
			drmModeFreePlane(pl);
		}
		if (pr) drmModeFreePlaneResources(pr);
		if (res) drmModeFreeResources(res);
		return plane;
	}

	bool Display::makeBuf(Buf& b, int width, int height)
	{
		drm_mode_create_dumb c = {};
		c.width = width; c.height = height; c.bpp = 32;
		if (drmIoctl(fd, DRM_IOCTL_MODE_CREATE_DUMB, &c)) return false;
		b.handle = c.handle; b.pitch = c.pitch; b.size = c.size;
		uint32_t handles[4] = { b.handle }, pitches[4] = { b.pitch }, offsets[4] = { 0 };
		if (drmModeAddFB2(fd, width, height, 0x34325258 /* XR24 */, handles, pitches, offsets, &b.fb, 0)) return false;
		drm_mode_map_dumb m = {};
		m.handle = b.handle;
		if (drmIoctl(fd, DRM_IOCTL_MODE_MAP_DUMB, &m)) return false;
		void* p = mmap(nullptr, b.size, PROT_READ | PROT_WRITE, MAP_SHARED, fd, m.offset);
		if (p == MAP_FAILED) return false;
		b.map = (uint8_t*)p;
		memset(b.map, 0, b.size);
		return true;
	}

	void Display::freeBuf(Buf& b)
	{
		if (b.map) munmap(b.map, b.size);
		if (b.fb && fd >= 0) drmModeRmFB(fd, b.fb);
		if (b.handle && fd >= 0) { drm_mode_destroy_dumb d = {}; d.handle = b.handle; drmIoctl(fd, DRM_IOCTL_MODE_DESTROY_DUMB, &d); }
		b = Buf();
	}

	PanelGeometry Display::geometry(int screen) const
	{
		if (screen < 0 || screen > 1 || fd < 0) return {};
		const auto& panel = p[screen];
		return {panel.width, panel.height, panel.rotation};
	}

	static void planesUpright(int fd);

	bool Display::open(const std::string& top, std::string& err, bool deferDuoModeset)
	{
		close();
		std::string bottom = getenv("BANANA_BOTTOM") ? getenv("BANANA_BOTTOM") : "";
		int rotation = 0;
		if (const char* r = getenv("BANANA_TOP_ROTATION"))
		{
			if (!strcmp(r, "90")) rotation = 90;
			else if (!strcmp(r, "180")) rotation = 180;
			else if (!strcmp(r, "270")) rotation = 270;
			else if (strcmp(r, "0")) { err = "BANANA_TOP_ROTATION must be 0, 90, 180 or 270"; return false; }
		}
		if (bottom == top) { err = "top and bottom connectors must differ"; return false; }
		if (rotation && bottom.empty()) { err = "rotation requires BANANA_BOTTOM"; return false; }
        // Only the exact SM external-owner session may exercise native KMS.
        // Existing Lite and RGDS scheduling/modesetting remain untouched.
        const auto smPolicy = installedRetroidDisplayPolicy();
        const bool sm = smPolicy.profile && smPolicy.profile->sm7750;
        if (smPolicy.retroid && !smPolicy.profile) {
            // Preserve historical Lite model handling; reject unknown SM family
            // only when the immutable name indicates an SM owner profile.
            std::string marker; std::getline(std::ifstream("/etc/banana/board"),marker);
            if (marker=="retroid-duo" || marker=="retroid-duo-lite-plus" ||
                marker=="duo" || marker=="duolite-plus") {
                err="SM7750 image/DT identity mismatch"; return false;
            }
        }
        if (sm && (!smPolicy.ownerTest || handOver || deferDuoModeset ||
            top!=smPolicy.profile->top.connector || bottom!=smPolicy.profile->bottom.connector ||
            rotation!=smPolicy.profile->top.geometry.rotation)) {
            err="SM7750 external-owner display not admitted"; return false;
        }
		std::vector<std::string> cards;
		if (DIR* d = opendir("/dev/dri"))
		{
			while (dirent* e = readdir(d))
				if (!strncmp(e->d_name, "card", 4)) cards.push_back(std::string("/dev/dri/") + e->d_name);
			closedir(d);
		}
		std::sort(cards.begin(), cards.end());
		// the panels' connector type from the top one's name ("DSI-2"; "Virtual-2" on QEMU's virtio GPU)
		std::string type = top.substr(0, top.find('-'));
		err = "no DRM device with two connected " + type + " panels";
		if (!bottom.empty()) err = "no DRM device with connected " + top + " and " + bottom;
		for (auto& path : cards)
		{
			int f = ::open(path.c_str(), O_RDWR | O_CLOEXEC);
			if (f < 0) continue;
			drmModeRes* res = drmModeGetResources(f);
			if (!res) { ::close(f); continue; }
			struct Found { uint32_t conn, crtc; drmModeModeInfo mode; bool top; std::vector<drmModeModeInfo> modes; std::string name; std::vector<uint32_t> crtcs; };
			std::vector<Found> found;
			for (int i = 0; i < res->count_connectors && found.size() < 2; i++)
			{
				drmModeConnector* c = drmModeGetConnector(f, res->connectors[i]);
				if (!c) continue;
				const char* tn = drmModeGetConnectorTypeName(c->connector_type);
				std::string name = tn ? std::string(tn) + "-" + std::to_string(c->connector_type_id) : "";
				bool selected = bottom.empty() ? tn && type == tn : name == top || name == bottom;
				if (selected && c->connection == DRM_MODE_CONNECTED && c->count_modes > 0)
				{
					// the mode: the kernel command line's (video=<connector>:<mode>) first, then the panel's preferred one
					drmModeModeInfo mode = c->modes[0];
					for (int m = 0; m < c->count_modes; m++)
						if (c->modes[m].type & DRM_MODE_TYPE_PREFERRED) { mode = c->modes[m]; break; }
					for (int m = 0; m < c->count_modes; m++)
						if (c->modes[m].type & DRM_MODE_TYPE_USERDEF) { mode = c->modes[m]; break; }
					std::vector<drmModeModeInfo> modes(c->modes, c->modes + c->count_modes);
					std::vector<uint32_t> crtcs;
					uint32_t possible = 0;
					for (int e = 0; e < c->count_encoders; e++) {
						drmModeEncoder* enc = drmModeGetEncoder(f, c->encoders[e]);
						if (!enc) continue;
						possible |= enc->possible_crtcs;
						drmModeFreeEncoder(enc);
					}
					for (int k = 0; k < res->count_crtcs && k < 32; ++k)
						if (possible & (1u << k)) crtcs.push_back(res->crtcs[k]);
					if (!crtcs.empty())
						found.push_back({c->connector_id, 0, mode, top == name, modes, name, crtcs});
				}
				drmModeFreeConnector(c);
			}
			drmModeFreeResources(res);
			if (found.size() < 2 || !selectPanelCrtcs(found[0].crtcs, found[1].crtcs, found[0].crtc, found[1].crtc))
				{ ::close(f); continue; }
			// screen 0 is the top panel: the named connector, else the second one
			if (!found[0].top && !found[1].top) std::swap(found[0], found[1]);
			if (found[1].top) std::swap(found[0], found[1]);
            if (sm) {
                bool matched=true;
                for (int lane=0;lane<2;lane++) {
                    const auto& required=lane?smPolicy.profile->bottom:smPolicy.profile->top;
                    const auto it=std::find_if(found[lane].modes.begin(),found[lane].modes.end(),
                        [&](const drmModeModeInfo& m) {
                            return sm7750InitialTiming(required.geometry,m.hdisplay,m.vdisplay,m.clock,
                                m.htotal,m.vtotal,(m.flags&(DRM_MODE_FLAG_INTERLACE|DRM_MODE_FLAG_DBLSCAN))!=0,m.vscan);
                        });
                    if(it==found[lane].modes.end()){matched=false;break;}
                    found[lane].mode=*it;
                }
                if (!matched || !validRetroidDisplayTopology(*smPolicy.profile,
                    {found[0].name,{found[0].mode.hdisplay,found[0].mode.vdisplay,rotation},found[0].conn,found[0].crtc},
                    {found[1].name,{found[1].mode.hdisplay,found[1].mode.vdisplay,0},found[1].conn,found[1].crtc})) {
                    err="SM7750 exact 60 Hz owner display topology missing"; ::close(f); continue;
                }
            }
			// the panels' preferred modes differ (a display that isn't the RG DS's pair): the bottom one takes the top's
			// size when it has it
			if (bottom.empty() && (found[0].mode.hdisplay != found[1].mode.hdisplay || found[0].mode.vdisplay != found[1].mode.vdisplay))
				for (auto& m : found[1].modes)
					if (m.hdisplay == found[0].mode.hdisplay && m.vdisplay == found[0].mode.vdisplay) { found[1].mode = m; break; }
			if (bottom.empty() && (found[0].mode.hdisplay != found[1].mode.hdisplay || found[0].mode.vdisplay != found[1].mode.vdisplay))
			{
				err = "the two panels have different modes";
				::close(f);
				continue;
			}
			fd = f;
			// the master: the boot's early light-up (--panels-on) may still hold it for a moment; it gives it up as soon
			// as its modesets are queued (a second at most)
			masterAtOpen = handOver;
			for (int t = 0; !handOver && t < (deferDuoModeset ? 4 : 100); t++) { if (drmSetMaster(fd) == 0) { masterAtOpen = true; break; } usleep(10000); }
			if (sm && !masterAtOpen) { err="SM7750 UI DRM master not acquired"; close(); return false; }
            int canvas = bottom.empty() ? 0 : 1;
			W = found[canvas].mode.hdisplay; H = found[canvas].mode.vdisplay;
			canvasW[0] = canvasW[1] = W;
			if (!bottom.empty())
				canvasW[0] = PanelGeometry{found[0].mode.hdisplay, found[0].mode.vdisplay, rotation}.canvasWidth(H);
			for (int s = 0; s < 2; s++)
			{
				p[s] = Panel();
				p[s].conn = found[s].conn; p[s].crtc = found[s].crtc;
				p[s].connName = found[s].name;
				memcpy(p[s].mode, &found[s].mode, sizeof p[s].mode);
				p[s].width = found[s].mode.hdisplay; p[s].height = found[s].mode.vdisplay;
				p[s].rotation = s == 0 ? rotation : 0;
				if (!makeBuf(p[s].buf[0], p[s].width, p[s].height) || !makeBuf(p[s].buf[1], p[s].width, p[s].height))
					{ err = "can't make scanout buffers"; close(); return false; }
			}
			if (deferDuoModeset) {
				if (!masterAtOpen || handOver || !duoLiteGeometry()) {
					err = "fresh Duo Lite return requires the native panels and DRM master";
					close();
					return false;
				}
				planesUpright(fd);
				return true; // never show the newly allocated zero buffers
			}
			// panels still dark (the boot): both lit at once; else (lit, or the driver won't) as always
			const char* serial = std::getenv("BANANA_SERIAL_MODESET");
			if (sm) {
                // Require two real accepted modesets and both flip completions;
                // no legacy fallback or environment-selected serial path.
                if(!lightBoth()) { err="SM7750 native two-panel flip admission failed"; close(true); return false; }
            } else if (serial && !strcmp(serial, "1") && !handOver) {
				int before = failedSets;
				restore();
				if (failedSets != before) { err = "initial display modeset failed"; close(); return false; }
			} else if (!lightBoth() && !handOver) restore();
			return true;
		}
		return false;
	}

	// Both panels lit at the same time. At the boot they are off, and lighting one sleeps ~200 ms in the panel driver
	// (generic_panel_prepare: 20 + 10 + 50 ms, its init sequence, 120 ms); drmModeSetCrtc did one after the other
	// (~0.65 s from banana-ui's start to its first frame on the RG DS, 20 ms on a restart with them lit). One nonblocking
	// atomic modeset per CRTC instead, so the two power-ups overlap (the display controller's own part is under its
	// lock), then the wait for both. false, with nothing changed, when both are lit already or the driver won't
	bool Display::lightBoth()
	{
		bool dark = false;
		for (int s = 0; s < 2; s++)
			if (drmModeCrtc* c = drmModeGetCrtc(fd, p[s].crtc)) { if (!c->mode_valid) dark = true; drmModeFreeCrtc(c); }
		if (!dark || drmSetClientCap(fd, DRM_CLIENT_CAP_ATOMIC, 1)) return false;
		drmModeAtomicReq* req[2] = {};
		uint32_t blob[2] = {};
		bool ok = true;
		uint32_t reserved = 0;
		for (int s = 0; s < 2 && ok; s++)
		{
			uint32_t plane = primaryPlane(fd, p[s].crtc, reserved);
			reserved = plane;
			uint32_t modeId = propId(fd, p[s].crtc, DRM_MODE_OBJECT_CRTC, "MODE_ID");
			uint32_t active = propId(fd, p[s].crtc, DRM_MODE_OBJECT_CRTC, "ACTIVE");
			uint32_t connCrtc = propId(fd, p[s].conn, DRM_MODE_OBJECT_CONNECTOR, "CRTC_ID");
			const char* names[] = { "FB_ID", "CRTC_ID", "SRC_X", "SRC_Y", "SRC_W", "SRC_H", "CRTC_X", "CRTC_Y", "CRTC_W", "CRTC_H" };
			const uint64_t values[] = { p[s].buf[p[s].front].fb, p[s].crtc, 0, 0, (uint64_t)p[s].width << 16, (uint64_t)p[s].height << 16, 0, 0, (uint64_t)p[s].width, (uint64_t)p[s].height };
			ok = plane && modeId && active && connCrtc && !drmModeCreatePropertyBlob(fd, p[s].mode, sizeof p[s].mode, &blob[s]);
			req[s] = drmModeAtomicAlloc();
			ok = ok && req[s] && drmModeAtomicAddProperty(req[s], p[s].crtc, modeId, blob[s]) >= 0 &&
				drmModeAtomicAddProperty(req[s], p[s].crtc, active, 1) >= 0 && drmModeAtomicAddProperty(req[s], p[s].conn, connCrtc, p[s].crtc) >= 0;
			for (int k = 0; k < 10 && ok; k++)
			{
				uint32_t id = propId(fd, plane, DRM_MODE_OBJECT_PLANE, names[k]);
				ok = id && drmModeAtomicAddProperty(req[s], plane, id, values[k]) >= 0;
			}
		}
		// (the flip events' counter is a member, not a local: one that comes after the second's wait below would
		// otherwise be written into a stack frame that is gone, review 0.4.3)
		int& waiting = lightWaiting;
		waiting = 0;
		int lit = 0;
		const uint32_t commitFlags = DRM_MODE_ATOMIC_ALLOW_MODESET | DRM_MODE_ATOMIC_NONBLOCK | DRM_MODE_PAGE_FLIP_EVENT;
		for (int s = 0; s < 2 && ok; s++)
		{
			// a failed commit (the panel's power-up, its mode, a property) is retried once after a delay, blocking
			// and with ALLOW_MODESET; both the failure and the retry's outcome are logged with the panel's connector
			// and CRTC: a dark panel beside a working one had nothing said about it
			CommitResult r = commitWithRetry(
				[&](uint32_t f) { return drmModeAtomicCommit(fd, req[s], f, &lightWaiting); },
				commitFlags,
				[&](int attempt, uint32_t f, int result, int e)
				{
					const char* what = attempt == 1 ? "atomic commit failed"
						: result == 0 ? "atomic commit retry succeeded" : "atomic commit retry failed";
					if (attempt == 1)
						displayLog("%s (panel %d, connector %s id %u, CRTC %u, flags 0x%x): %s (%d); retrying once "
							"blocking in %d ms%s", what, s, p[s].connName.c_str(), p[s].conn, p[s].crtc, f,
							e ? strerror(e) : "no errno", e, kRetryDelayMs,
							(f & kAtomicAllowModeset) ? " (ALLOW_MODESET already set)" : " with ALLOW_MODESET");
					else if (result == 0)
						displayLog("%s (panel %d, connector %s id %u, CRTC %u, flags 0x%x)",
							what, s, p[s].connName.c_str(), p[s].conn, p[s].crtc, f);
					else
						displayLog("%s (panel %d, connector %s id %u, CRTC %u, flags 0x%x): %s (%d)",
							what, s, p[s].connName.c_str(), p[s].conn, p[s].crtc, f, e ? strerror(e) : "no errno", e);
				});
			if (r.ok) { waiting++; lit++; }
		}
		// --panels-on: the master given up now (the menu can take the display while the panels power up), the wait
		// longer (the RG DS Plus's panels take ~1.2 s): its fd closed on the way, the scanout's black buffers go with it
		// and the panels stay lit for the menu
		if (handOver) drmDropMaster(fd);
		// both done (a flip event each), a second at most (3 for --panels-on)
		for (int t = 0; t < (handOver ? 300 : 100) && waiting > 0; t++)
		{
			pollfd pf = { fd, POLLIN, 0 };
			if (poll(&pf, 1, 10) > 0)
			{
				drmEventContext ev = {};
				ev.version = 2;
				ev.page_flip_handler = flipDone;
				drmHandleEvent(fd, &ev);
			}
		}
		for (int s = 0; s < 2; s++)
		{
			if (req[s]) drmModeAtomicFree(req[s]);
			if (blob[s]) drmModeDestroyPropertyBlob(fd, blob[s]);
		}
		const bool both = lit == 2 && waiting == 0;
		if (!both)
			displayLog("lightBoth: %d of 2 panels' modesets queued, %d flip event%s still pending%s",
				lit, waiting, waiting == 1 ? "" : "s", handOver ? " (handing over)" : "");
		return both;
	}

	// Every plane upright: a plane's rotation outlives the program that set it, and the menu draws with the legacy
	// calls, which never set it. A game that turned the panels' planes (Pocket Native leaves the RG DS Plus's at
	// rotate-180 + reflect-x, its GL picture's way up) had the menu upside down after it. Only planes not upright are
	// touched (a property read each otherwise).
	static void planesUpright(int fd)
	{
		drmSetClientCap(fd, DRM_CLIENT_CAP_UNIVERSAL_PLANES, 1);
		drmModePlaneRes* pr = drmModeGetPlaneResources(fd);
		for (uint32_t j = 0; pr && j < pr->count_planes; j++)
			if (drmModeObjectProperties* pp = drmModeObjectGetProperties(fd, pr->planes[j], DRM_MODE_OBJECT_PLANE))
			{
				for (uint32_t i = 0; i < pp->count_props; i++)
					if (drmModePropertyRes* p = drmModeGetProperty(fd, pp->props[i]))
					{
						if (!strcmp(p->name, "rotation") && pp->prop_values[i] != DRM_MODE_ROTATE_0 &&
							drmModeObjectSetProperty(fd, pr->planes[j], DRM_MODE_OBJECT_PLANE, p->prop_id, DRM_MODE_ROTATE_0) == 0)
							fprintf(stderr, "banana-ui: display: plane %u was turned (rotation 0x%llx): upright again\n",
								pr->planes[j], (unsigned long long)pp->prop_values[i]);
						drmModeFreeProperty(p);
					}
				drmModeFreeObjectProperties(pp);
			}
		drmModeFreePlaneResources(pr);
	}

	// drmModeSetCrtc with a failure logged: the operation, panel, connector and CRTC. The first three and then every
	// 120th per panel are logged: a flip falling back to SetCrtc every frame with no master would fill the log.
	bool Display::setCrtc(int s, uint32_t fb, const char* op)
	{
		Panel& pn = p[s];
		errno = 0;
		int result = fb ? drmModeSetCrtc(fd, pn.crtc, fb, 0, 0, &pn.conn, 1, (drmModeModeInfo*)pn.mode)
			: drmModeSetCrtc(fd, pn.crtc, 0, 0, 0, nullptr, 0, nullptr);
		if (result == 0) return true;
		const int e = errnoOf(result);
		if (++pn.setFails <= 3 || pn.setFails % 120 == 0)
			displayLog("SetCrtc failed (%s, panel %d, connector %s id %u, CRTC %u, fb %u%s, failure %d): %s (%d)",
				op, s, pn.connName.c_str(), pn.conn, pn.crtc, fb, fb ? "" : ", off", pn.setFails,
				e ? strerror(e) : "no errno", e);
		return false;
	}

	void Display::restore()
	{
		if (fd < 0 || originalReturnPending || !leaveHome(true)) return;
		drmSetMaster(fd);
		if (leased < 0) planesUpright(fd);
		for (auto& panel : p) panel.transformedValid[0] = panel.transformedValid[1] = false;
		for (int s = 0; s < 2; s++) {
			if (panelLeased(s) || (s == 0 && menuOwnsLeased)) continue;
			if (!setCrtc(s, p[s].buf[p[s].front].fb, "restore")) failedSets++;
		}
		pending = 0;
	}

	// every panel the menu owns to black at once (see kms.h): both buffers zeroed, the first modeset up, and the flip
	// bookkeeping reset so the menu's next present() writes a full frame into the hidden buffer and flips to it
	void Display::blank()
	{
		if (fd < 0 || originalReturnPending || !leaveHome(true)) return;
		for (int s = 0; s < 2; s++)
		{
			if (panelLeased(s) || (s == 0 && menuOwnsLeased)) continue;
			Panel& pn = p[s];
			for (int b = 0; b < 2; b++)
				if (pn.buf[b].map) memset(pn.buf[b].map, 0, pn.buf[b].size);
			pn.front = 0;
			pn.missed[0] = Damage();
			pn.missed[1] = Damage();
			pn.transformedValid[0] = pn.transformedValid[1] = false;
			drmSetMaster(fd);
			setCrtc(s, pn.buf[0].fb, "blank");
		}
		pending = 0;
	}

	// a CRTC's property by name: its id, and its value (0, 0 when there is none)
	static uint32_t crtcProp(int fd, uint32_t crtc, const char* name, uint64_t* value = nullptr)
	{
		uint32_t id = 0;
		drmModeObjectProperties* props = drmModeObjectGetProperties(fd, crtc, DRM_MODE_OBJECT_CRTC);
		for (uint32_t i = 0; props && i < props->count_props && !id; i++)
		{
			drmModePropertyRes* pr = drmModeGetProperty(fd, props->props[i]);
			if (pr && !strcmp(pr->name, name)) { id = pr->prop_id; if (value) *value = props->prop_values[i]; }
			drmModeFreeProperty(pr);
		}
		drmModeFreeObjectProperties(props);
		return id;
	}

	std::string Display::setColors(const ScreenColors& c)
	{
		if (!leaveHome(true)) return "home flip did not drain";
		colors = c;
		return applyColors(leased >= 0 ? leased : 0);
	}

	std::string Display::applyColors(int prefer)
	{
		const ScreenColors& c = colors;
		int target = c.tableScreen(prefer);
		// the other screen corrected, when both are: what the menu draws there, corrected as it is copied out (#74).
		// The buffers drawn before the change are copied again in full on the next frames.
		int soft = target >= 0 && c.corrected(1 - target) ? 1 - target : -1;
		if (soft >= 0) softTable.build(c.cal[soft]);
		if (soft != softScreen || soft >= 0)
			for (int s = 0; s < 2; ++s) p[s].missed[0] = p[s].missed[1] = Damage{ 0, 0, canvasW[s], H };
		softScreen = soft;
		if (fd < 0) return "no display";
		// the other screen's table off first: the kernel refuses a second one
		for (int s = 0; s < 2; s++)
		{
			if (s == target) continue;
			uint64_t cur = 0;
			uint32_t id = crtcProp(fd, p[s].crtc, "GAMMA_LUT", &cur);
			if (id && cur && drmModeObjectSetProperty(fd, p[s].crtc, DRM_MODE_OBJECT_CRTC, id, 0) != 0)
				return std::string("clearing screen ") + std::to_string(s) + "'s table: " + strerror(errno);
		}
		if (target < 0) return "";
		uint64_t size = 0;
		uint32_t id = crtcProp(fd, p[target].crtc, "GAMMA_LUT", nullptr);
		crtcProp(fd, p[target].crtc, "GAMMA_LUT_SIZE", &size);
		if (!id || size < 2) return "the screen has no colour table";
		std::vector<drm_color_lut> lut(size);
		for (uint64_t i = 0; i < size; i++)
		{
			float in = (float)i / (float)(size - 1);
			lut[i].red = (uint16_t)std::lround(c.cal[target].apply(0, in) * 65535);
			lut[i].green = (uint16_t)std::lround(c.cal[target].apply(1, in) * 65535);
			lut[i].blue = (uint16_t)std::lround(c.cal[target].apply(2, in) * 65535);
			lut[i].reserved = 0;
		}
		// the same table already there: left alone (setting one switches the table off for a frame: a flash on every
		// return from a game)
		{
			uint64_t cur = 0;
			crtcProp(fd, p[target].crtc, "GAMMA_LUT", &cur);
			drmModePropertyBlobRes* b = cur ? drmModeGetPropertyBlob(fd, (uint32_t)cur) : nullptr;
			bool same = b && b->length == lut.size() * sizeof(drm_color_lut) && !memcmp(b->data, lut.data(), b->length);
			drmModeFreePropertyBlob(b);
			if (same) return "";
		}
		uint32_t blob = 0;
		if (drmModeCreatePropertyBlob(fd, lut.data(), lut.size() * sizeof(drm_color_lut), &blob) != 0)
			return std::string("the table: ") + strerror(errno);
		int r = drmModeObjectSetProperty(fd, p[target].crtc, DRM_MODE_OBJECT_CRTC, id, blob);
		int e = errno;
		drmModeDestroyPropertyBlob(fd, blob);	// (the CRTC keeps its own reference)
		return r == 0 ? "" : std::string("setting the table: ") + strerror(e);
	}

    bool Display::duoLiteGeometry() const
    {
        return fd >= 0 && p[0].conn && p[1].conn && p[0].conn != p[1].conn &&
            p[0].connName == "DSI-1" && p[1].connName == "DP-1" && p[0].rotation == 270 &&
            p[1].rotation == 0 && p[0].crtc && p[1].crtc && p[0].crtc != p[1].crtc &&
            p[0].width == 1080 && p[0].height == 1920 && p[1].width == 1280 && p[1].height == 960;
    }

    bool Display::beginQtDiagnostic()
    {
        if(qtDiagnostic||!qtFlip.idle()||!duoLiteGeometry()||!masterAtOpen||leased>=0||
           duoLeased||menuOwnsLeased||originalReturnPending||lightWaiting||rpgFd>=0||
           drmIsMaster(fd)!=1||!leaveHome(true)||flipPending()||canvasW[0]!=1707||H!=960)
            return false;
        auto* roster=drmModeListLessees(fd);
        bool exact=roster&&roster->count==0;
        if(roster)drmFree(roster);
        if(!exact)return false;
        for(int i=0;i<2;i++) {
            auto* c=drmModeGetCrtc(fd,p[i].crtc);
            bool ok=c&&c->mode_valid&&c->buffer_id==p[i].buf[p[i].front].fb&&
                c->mode.hdisplay==p[i].width&&c->mode.vdisplay==p[i].height&&
                !(c->mode.flags&(DRM_MODE_FLAG_INTERLACE|DRM_MODE_FLAG_DBLSCAN))&&c->mode.vscan<=1&&
                c->mode.htotal>=p[i].width&&c->mode.vtotal>=p[i].height&&
                uint64_t(c->mode.clock)*1000000>=uint64_t(59500)*c->mode.htotal*c->mode.vtotal&&
                uint64_t(c->mode.clock)*1000000<=uint64_t(60500)*c->mode.htotal*c->mode.vtotal;
            if(c)drmModeFreeCrtc(c);
            if(!ok)return false;
        }
        qtDiagnostic=true;return true;
    }
    bool Display::presentQtDiagnostic(const uint32_t* pixels,uint64_t sequence)
    {
        if(!qtDiagnostic||!pixels||!duoLiteGeometry()||flipPending()||!qtFlip.idle()||
           homeActive||leased>=0||drmIsMaster(fd)!=1)return false;
        auto& top=p[0];const int back=top.front^1;
        if(!top.buf[back].fb||!top.buf[back].map)return false;
        const auto ticket=qtFlip.prepare(sequence,top.crtc);
        if(!ticket)return false;
        // Use the existing logical 1707x960 -> native portrait rotation/scaling
        // only once. The headless compositor has normal logical orientation.
        copyPanel(0,top,back,pixels,Damage{0,0,canvasW[0],H},false);
        if(drmModePageFlip(fd,top.crtc,top.buf[back].fb,DRM_MODE_PAGE_FLIP_EVENT,
                           reinterpret_cast<void*>(ticket))!=0) {
            qtFlip.rejected(ticket);return false; // no modeset/optimistic ACK
        }
        pending++;top.front=back;
        top.missed[0]=top.missed[1]=Damage{0,0,canvasW[0],H};
        top.transformedValid[0]=top.transformedValid[1]=false;
        return true;
    }
    bool Display::endQtDiagnostic()
    {
        if(!qtDiagnostic||flipPending()||!qtFlip.idle())return false;
        qtDiagnostic=false;return true;
    }

    bool Display::verifiedDuoTopLeaseProfile() const
    {
        return duoLiteGeometry() && masterAtOpen && leased == 0 && !duoLeased && singleLessee;
    }

    bool Display::singleLeaseReleased() const
    {
        if (!singleLessee || drmIsMaster(fd) != 1) return false;
        drmModeLesseeListPtr roster = drmModeListLessees(fd);
        if (!roster) return false;
        const bool released = !roster->count || std::find(roster->lessees,
            roster->lessees + roster->count, singleLessee) == roster->lessees + roster->count;
        drmFree(roster);
        return released;
    }

    bool Display::duoFbneoOwnerReady() const
    {
        if (!verifiedDuoTopLeaseProfile() || originalReturnPending || homeActive ||
            menuOwnsLeased || flipPending() || lightWaiting || rpgFd >= 0 ||
            drmIsMaster(fd)!=1) return false;
        drmModeCrtcPtr lower=drmModeGetCrtc(fd,p[1].crtc);
        const bool ready=lower && lower->mode_valid && lower->buffer_id &&
            lower->buffer_id==p[1].buf[p[1].front].fb;
        if (lower) drmModeFreeCrtc(lower);
        return ready;
    }

    bool Display::presentDuoFbneoLower(const uint32_t* pixels,uint32_t sequence)
    {
        if (!pixels || !sequence || !verifiedDuoTopLeaseProfile() ||
            originalReturnPending || homeActive || menuOwnsLeased || flipPending() ||
            lightWaiting || rpgFd>=0 || duoFbneoTicket || duoFbneoAck || duoGbadsTicket || duoGbadsAck ||
            drmIsMaster(fd)!=1 || duoFbneoCounter >= (UINTPTR_MAX>>3)-1)
            return false;
        const int back=p[1].front^1;
        // The only scanout owned here is the lower primary. The guest
        // cannot access it and no global DRM fd/connector is passed.
        copyPanel(1,p[1],back,pixels,Damage{0,0,canvasW[1],H},false);
        const uintptr_t token=(++duoFbneoCounter<<3)|4u;
        if (drmModePageFlip(fd,p[1].crtc,p[1].buf[back].fb,
             DRM_MODE_PAGE_FLIP_EVENT,reinterpret_cast<void*>(token))!=0)
            return false; // no modeset fallback while the guest owns top
        duoFbneoTicket=token;duoFbneoSequence=sequence;
        pending++;p[1].front=back;
        // The owner raster is not the Settings canvas. Restore all of that
        // canvas before alternating back to the dashboard.
        p[1].missed[0]=p[1].missed[1]=Damage{0,0,canvasW[1],H};
        p[1].transformedValid[0]=p[1].transformedValid[1]=false;
        return true;
    }

    bool Display::duoGbadsOwnerReady() const
    {
        if (!verifiedDuoTopLeaseProfile() || W!=1280 || H!=960 || canvasW[1]!=1280 ||
            !leasedPrimary || leasedOverlay || duoFbneoTicket || duoFbneoAck ||
            duoGbadsTicket || duoGbadsAck || originalReturnPending || homeActive ||
            menuOwnsLeased || flipPending() || lightWaiting || rpgFd>=0 ||
            drmIsMaster(fd)!=1) return false;
        auto* roster=drmModeListLessees(fd);
        const bool exact=roster && roster->count==1 && roster->lessees[0]==singleLessee;
        if(roster) drmFree(roster);
        if(!exact)return false;
        auto* lower=drmModeGetCrtc(fd,p[1].crtc);
        const bool ready=lower && lower->mode_valid && lower->buffer_id &&
            lower->buffer_id==p[1].buf[p[1].front].fb;
        if(lower)drmModeFreeCrtc(lower);
        return ready;
    }

    uintptr_t Display::presentDuoGbadsLower(const uint32_t* pixels)
    {
        if(!pixels||!duoGbadsOwnerReady()||duoGbadsCounter >= (UINTPTR_MAX>>3)-1)return 0;
        const int back=p[1].front^1;
        if(!p[1].buf[back].fb||!p[1].buf[back].map)return 0;
        copyPanel(1,p[1],back,pixels,Damage{0,0,1280,960},false);
        // Distinct tag 0 (nonzero token) from FBNeo (4), Home (1/2), original return (3/7).
        const uintptr_t token=(++duoGbadsCounter<<3);
        if(drmModePageFlip(fd,p[1].crtc,p[1].buf[back].fb,
            DRM_MODE_PAGE_FLIP_EVENT,reinterpret_cast<void*>(token))!=0)return 0;
        duoGbadsTicket=token;
        pending++;p[1].front=back;
        p[1].missed[0]=p[1].missed[1]=Damage{0,0,1280,960};
        p[1].transformedValid[0]=p[1].transformedValid[1]=false;
        return token;
    }

    bool Display::beginDuoGameReturn()
    {
        if (!verifiedDuoTopLeaseProfile() || menuOwnsLeased || flipPending() ||
            homeActive || originalReturnPending || lightWaiting || rpgFd >= 0 || !singleLeaseReleased())
            return false;
        // Keep the continuously owned lower panel only when the kernel still
        // scans our last FB. No guess about what the guest left on the top.
        drmModeCrtcPtr lower = drmModeGetCrtc(fd, p[1].crtc);
        const bool stillOurs = lower && lower->mode_valid && lower->buffer_id != 0 &&
            lower->buffer_id == p[1].buf[p[1].front].fb;
        if (lower) drmModeFreeCrtc(lower);
        if (!stillOurs) return false;
        // A guest can restore one of our old FBs on exit. Never render into
        // that active buffer: identify the currently scanned top first.
        drmModeCrtcPtr upper = drmModeGetCrtc(fd,p[0].crtc);
        if (!upper) return false;
        if (upper->buffer_id == p[0].buf[p[0].front^1].fb)
            p[0].front ^= 1;
        drmModeFreeCrtc(upper);
        armOriginalReturn();
        duoGameReturn = true;
        return true;
    }

    static uint64_t presentMonoUs()
    {
        timespec t{};
        if (clock_gettime(CLOCK_MONOTONIC,&t)!=0) return 0;
        return uint64_t(t.tv_sec)*1000000+uint64_t(t.tv_nsec)/1000;
    }
    void Display::armDuoFirstPresent(DuoFirstPresentTrace::Kind kind,double originMs)
    {
        if (!duoTrace.enabled || !duoLiteGeometry() || fd<0 || originMs<=0) return;
        uint64_t cap=0;
        const bool monotonic=drmGetCap(fd,DRM_CAP_TIMESTAMP_MONOTONIC,&cap)==0 && cap==1;
        firstPresentTrace.arm(kind,uint64_t(originMs*1000.),presentMonoUs(),monotonic);
    }
    static void reportFirstPresent(const DuoFirstPresentTrace::Receipt& r,unsigned sequence)
    {
        const char* kind=r.kind==DuoFirstPresentTrace::Kind::resume ? "resume" : "return";
        displayLog("duo-latency event=%s-first-present panel=%s source=%s origin_mono_us=%" PRIu64
                   " accepted_mono_us=%" PRIu64 " dispatch_mono_us=%" PRIu64 " seq=%u drm_us=%" PRIu64
                   " drm_monotonic=%d since_origin_ms=%.3f drm_since_origin_ms=%.3f callback_age_ms=%.3f",
                   kind,r.lane ? "bottom" : "top",r.event ? "drm-event" : "ioctl-accepted-only",
                   r.originUs,r.submitUs,r.dispatchUs,sequence,r.drmUs,int(r.drmMonotonic),
                   double(r.dispatchUs-r.originUs)/1000.,
                   r.drmMonotonic ? double(r.drmUs-r.originUs)/1000. : -1.,
                   r.drmMonotonic ? double(r.dispatchUs-r.drmUs)/1000. : -1.);
    }
    void Display::traceFirstAccepted(unsigned lane,uint64_t cookie)
    {
        if (firstPresentTrace.active()) firstPresentTrace.submitted(lane,cookie,presentMonoUs());
    }
    void Display::traceFirstAck(unsigned lane,uint64_t cookie,unsigned sec,unsigned usec,unsigned sequence)
    {
        if (!firstPresentTrace.active()) return;
        DuoFirstPresentTrace::Receipt r;
        const uint64_t stamp=usec<1000000 ? uint64_t(sec)*1000000+usec : 0;
        if (firstPresentTrace.acknowledged(lane,cookie,stamp,presentMonoUs(),r))
            reportFirstPresent(r,sequence);
    }
    void Display::traceFirstModeset(unsigned lane)
    {
        if (!firstPresentTrace.active()) return;
        DuoFirstPresentTrace::Receipt r;
        if (firstPresentTrace.modesetAccepted(lane,presentMonoUs(),r)) reportFirstPresent(r,0);
    }

    bool Display::presentFreshDuo(const uint32_t* const screens[2])
    {
        if (!duoLiteGeometry() || leased >= 0 || duoLeased || menuOwnsLeased ||
            originalReturnPending || homeActive || flipPending() || lightWaiting || drmIsMaster(fd) != 1)
            return false;
        submitted = false;
        // Reopened KMS can have no active CRTC. Stage both real rasters first;
        // unlike open()/blank(), neither modeset ever references a black BO.
        for (unsigned s=0;s<2;++s)
            copyPanel(s,p[s],p[s].front^1,screens[s],Damage{0,0,canvasW[s],H},false);
        bool all = true;
        for (int s : {1,0}) {
            auto& lane = p[s];
            int back = lane.front ^ 1;
            if (!setCrtc(s,lane.buf[back].fb,"fresh Duo game return")) {
                ++failedSets;
                all = false;
            } else {
                lane.missed[lane.front] = Damage{0,0,canvasW[s],H};
                lane.missed[back] = Damage{};
                lane.front = back;
                traceFirstModeset(s);
            }
        }
        submitted = all;
        return all;
    }

    void Display::originalMenu(bool on)
    {
        if (!on) { menuOwnsLeased = false; return; }
        if (originalReturnPending || !verifiedDuoTopLeaseProfile() || !leaveHome(true) ||
            flipPending() || lightWaiting || drmIsMaster(fd) != 1) return;
        // RA can restore the pre-launch FB by ID. A failed shadow allocation
        // must not grant ownership to a renderer that could overwrite that FB.
        if (!originalPanel.buf[0].fb) {
            const auto& top = p[0];
            originalPanel = Panel();
            originalPanel.rotation = top.rotation;
            originalPanel.width = top.width;
            originalPanel.height = top.height;
            if (!makeBuf(originalPanel.buf[0], top.width, top.height) ||
                !makeBuf(originalPanel.buf[1], top.width, top.height)) {
                displayLog("F menu: isolated buffers unavailable; keeping guest ownership");
                discardOriginalMenuBuffers();
                return;
            }
        }
        isolateOriginalMenu = true;
        menuOwnsLeased = true;
    }

    void Display::discardOriginalMenuBuffers()
    {
        for (auto& b : originalPanel.buf)
            freeBuf(b);
        originalPanel = Panel();
    }

    bool Display::reclaimAfterOriginalMenu(uint32_t retainedFb, bool guestOwned)
    {
        if (fd < 0 || leased != 0 || duoLeased || menuOwnsLeased || flipPending() || homeActive || originalReturnPending ||
            rpgFd >= 0 || !singleLessee || (!retainedFb && !isolatedOriginalPresented) ||
            drmIsMaster(fd) != 1)
            return false;
        // Only the kernel confirms the old lease was fully released.
        if (!singleLeaseReleased()) return false;
        if (retainedFb) {
            drmModeCrtcPtr now = drmModeGetCrtc(fd, p[0].crtc);
            const bool unchanged = now && now->buffer_id == retainedFb;
            if (now) drmModeFreeCrtc(now);
            if (!unchanged) return false;
            const bool isShadow = isolatedOriginalPresented &&
                (retainedFb == originalPanel.buf[0].fb || retainedFb == originalPanel.buf[1].fb);
            const bool isOldMenu = retainedFb == p[0].buf[0].fb || retainedFb == p[0].buf[1].fb;
            if (isOldMenu || guestOwned == isShadow) return false;
        }
        armOriginalReturn();
        return true;
    }

    void Display::armOriginalReturn()
    {
        resetOriginalReturn();
        originalReturnPending = true;
        for (unsigned s=0;s<2;++s) {
            p[s].missed[0] = p[s].missed[1] = Damage{0,0,canvasW[s],H};
            p[s].transformedValid[0] = p[s].transformedValid[1] = false;
        }
        leased = -1;
        singleLessee = leasedPrimary = leasedOverlay = 0;
        // Until fall back or both fresh acknowledgements, never modeset here.
    }

    bool Display::finishOriginalReturn()
    {
        if (!originalReturnPending || originalReturnSubmitted != 3u || originalReturnAcknowledged != 3u || flipPending() ||
            homeActive || leased >= 0 || duoLeased || menuOwnsLeased)
            return false;
        discardOriginalMenuBuffers();
        resetOriginalReturn();
        isolateOriginalMenu = isolatedOriginalPresented = false;
        return true;
    }

    bool Display::finishDuoUpperModeset()
    {
        // A game often destroys its KMS FB on exit. The upper page flip
        // cannot attach to an inactive CRTC. Do not discard the lower FB
        // and both dumb-buffer allocations just to enable the upper again.
        // EBUSY/EACCES or absent event are NOT evidence of inactivity.
        if (!duoGameReturn || !originalReturnPending || !originalReturnAttempted ||
            originalReturnSubmitted != 2u || originalReturnAcknowledged != 2u || flipPending() ||
            homeActive || leased >= 0 || duoLeased || menuOwnsLeased || rpgFd >= 0 ||
            (duoUpperFlipError != EINVAL && duoUpperFlipError != ENOENT) ||
            !duoLiteGeometry() || drmIsMaster(fd) != 1)
            return false;
        drmModeCrtcPtr lower=drmModeGetCrtc(fd,p[1].crtc);
        const bool lowerReady=lower && lower->mode_valid &&
            lower->buffer_id==p[1].buf[p[1].front].fb;
        if (lower) drmModeFreeCrtc(lower);
        if (!lowerReady) return false;
        const int back=p[0].front^1;
        drmModeCrtcPtr upper=drmModeGetCrtc(fd,p[0].crtc);
        const bool inactive=upper && !upper->buffer_id;
        if (upper) drmModeFreeCrtc(upper);
        if (!inactive) return false;
        // The copy was done by present() before its failed upper ioctl.
        // No pending FB can be reused and the lower is never modeset again.
        if (!setCrtc(0,p[0].buf[back].fb,"retained Duo upper return")) {
            ++failedSets;
            return false;
        }
        p[0].front=back;
        traceFirstModeset(0);
        p[0].missed[back]=Damage{};
        p[0].transformedValid[back]=softScreen!=0;
        p[0].missed[back^1]=Damage{0,0,canvasW[0],H};
        discardOriginalMenuBuffers();
        resetOriginalReturn();
        isolateOriginalMenu=isolatedOriginalPresented=false;
        submitted=true;
        return true;
    }

    void Display::resetOriginalReturn()
    {
        originalReturnPending = originalReturnAttempted = false;
        duoGameReturn = false; duoUpperFlipError = 0;
        originalReturnSubmitted = originalReturnAcknowledged = 0;
        originalReturnTicket[0] = originalReturnTicket[1] = 0;
        // The sequence stays unique across multiple sessions on this Display.
    }

	void Display::close(bool revokeBeforeFree)
	{
		duoTrace.reset();
        firstPresentTrace.reset();
		rpgMenuClose();
		if (fd < 0) return;
        const bool drained = !revokeBeforeFree && leaveHome(true);
        if (!drained || flipPending() || lightWaiting || isolatedOriginalPresented) {
            // Revoke ownership before unmapping a queued Home BO or a shadow
            // F buffer that may still be active on a failed return.
            ::close(fd);
            fd = -1;
            homeFlip.resetAfterModeset(false,{0,0},{},true);
            homeActive = false;
        }
        discardOriginalMenuBuffers();
        isolateOriginalMenu = isolatedOriginalPresented = false;
        resetOriginalReturn();
        singleLessee = 0;
        duoFbneoTicket=0;duoFbneoSequence=duoFbneoAck=0;
        duoGbadsTicket=duoGbadsAck=0;
        qtDiagnostic=false;qtFlip.reset();
        for (auto& pn : p) { freeBuf(pn.buf[0]); freeBuf(pn.buf[1]); }
		if (fd >= 0) ::close(fd);	// (a lease ends with its lessor's master)
		fd = -1;
		pending = 0;
		leased = -1;
		menuOwnsLeased = false;
		duoLeased=false;
		leasedPrimary=leasedOverlay=0;
	}

    void Display::copyPanel(int s, Panel& pn, int back, const uint32_t* pixels, Damage d, bool homeDamageTrial)
    {
		d.x0 = std::max(d.x0, 0); d.y0 = std::max(d.y0, 0);
		int sw = canvasW[s];
		d.x1 = std::min(d.x1, sw); d.y1 = std::min(d.y1, H);
		if (d.empty()) return;
		Buf& bf = pn.buf[back];
		// only the columns that changed: the scanout buffer is uncached, every byte written costs
		size_t n = (size_t)(d.x1 - d.x0) * 4;
		const bool fitted = pn.rotation || pn.width != sw || pn.height != H;
		if (fitted && s == softScreen)
		{
			pn.transformedValid[back] = false;
			static thread_local std::vector<uint32_t> corrected;
			corrected.resize((size_t)sw * H);
			for (int y = 0; y < H; y++)
				softTable.row(corrected.data() + (size_t)y * sw, pixels + (size_t)y * sw, sw);
			fitScanout(bf.map, bf.pitch, pn.width, pn.height, pn.rotation, corrected.data(), sw, H,
				nullptr,liteVectorScanout && s==0 && !qtDiagnostic);
		}
		else if (fitted)
		{
			const ScanoutRect changed{d.x0, d.y0, d.x1, d.y1};
			// Keep the flip order and two-buffer damage history unchanged.
			const bool partial = homeDamageTrial && s == 0 && leased < 0 &&
				pn.rotation == 270 && pn.transformedValid[back];
			fitScanout(bf.map, bf.pitch, pn.width, pn.height, pn.rotation, pixels, sw, H,
				partial ? &changed : nullptr,liteVectorScanout && s==0 && !qtDiagnostic);
			pn.transformedValid[back] = true;
		}
		else if (s == softScreen)
		{
			// (the screen without the colour table, corrected here: a row at a time into cached memory, then copied out
			// as before, the scanout buffer being uncached)
			static thread_local std::vector<uint32_t> row;
			row.resize((size_t)sw);
			for (int y = d.y0; y < d.y1; y++)
			{
				softTable.row(row.data(), pixels + (size_t)y * sw + d.x0, d.x1 - d.x0);
				memcpy(bf.map + (size_t)y * bf.pitch + (size_t)d.x0 * 4, row.data(), n);
			}
		}
		else
			for (int y = d.y0; y < d.y1; y++)
				memcpy(bf.map + (size_t)y * bf.pitch + (size_t)d.x0 * 4, pixels + (size_t)y * sw + d.x0, n);
    }

    bool Display::homeAvailable() const
    {
        return fd >= 0 && masterAtOpen && !homeDisabled && !qtDiagnostic && leased < 0 && !duoLeased &&
            !menuOwnsLeased && !originalReturnPending && rpgFd < 0 &&
            !lightWaiting && p[0].rotation == 270 && p[0].crtc && p[1].crtc && p[0].crtc != p[1].crtc;
    }
    bool Display::verifiedDuoMenuProfile() const
    {
        return homeAvailable() && p[0].conn && p[1].conn && p[1].rotation == 0;
    }
    bool Display::homeCanDraw() const
    {
        return homeAvailable() && !pending && (!homeActive ||
            (homeFlip.mode() == HomeFlipScheduler<Damage>::Mode::independent &&
             (!homeFlip.pending(0) || !homeFlip.pending(1))));
    }
    bool Display::homeHasWork() const
    {
        return homeActive && homeCanDraw() &&
            ((!homeFlip.pending(0) && homeFlip.deferred(0)) ||
             (!homeFlip.pending(1) && homeFlip.deferred(1)));
    }
    bool Display::leaveHome(bool wait)
    {
        if (!homeActive) return true;
        homeFlip.beginHandoff();
        auto until=std::chrono::steady_clock::now()+std::chrono::milliseconds(250);
        while (wait && !homeFlip.drained() && std::chrono::steady_clock::now()<until) {
            pollfd pf={fd,POLLIN,0};
            int r=poll(&pf,1,10);
            if (r>0 && (pf.revents&POLLIN)) handleEvents();
            else if(r<0 && errno!=EINTR) break;
        }
        if (!homeFlip.drained()) {
            if (wait) {
                homeDisabled=true;
                displayLog("independent Home flip drain timed out; no modeset or buffer reuse");
            }
            return false;
        }
        for (int i=0;i<2;++i) {
            p[i].front=static_cast<int>(homeFlip.front(i));
            p[i].missed[0]=p[i].missed[1]=Damage{0,0,canvasW[i],H};
            p[i].transformedValid[0]=p[i].transformedValid[1]=false;
        }
        homeActive=false;
        return true;
    }
    using TraceClock = std::chrono::steady_clock;
    static unsigned workUs(TraceClock::time_point from, TraceClock::time_point to)
    {
        return static_cast<unsigned>(std::chrono::duration_cast<std::chrono::microseconds>(to - from).count());
    }
    static unsigned damagePixels(const Damage& dmg)
    {
        return dmg.empty() ? 0u : static_cast<unsigned>(dmg.x1 - dmg.x0) * static_cast<unsigned>(dmg.y1 - dmg.y0);
    }

    bool Display::presentHome(const uint32_t* const screens[2], const Damage dmg[2], bool partial)
    {
        submitted=false;
        using Outcome = HomeFramePacer::Outcome;
        homeOutcome=Outcome::drain;
        if (!homeAvailable() || pending) return false;
        if (!homeActive) {
            if (!homeFlip.resetAfterModeset(true,{static_cast<unsigned>(p[0].front),static_cast<unsigned>(p[1].front)},
                  {Damage{0,0,canvasW[0],H},Damage{0,0,canvasW[1],H}})) return false;
            homeActive=true;
        }
        homeFlip.stage(0,dmg[0]); homeFlip.stage(1,dmg[1]);
        using Flip = HomeFlipScheduler<Damage>;
        const bool measure = duoTrace.measuring();
        unsigned copyUs = 0;
        TraceClock::time_point copyEnd;
        const auto r=homeFlip.present([&](const Flip::Plan& q) {
            const auto copyStart = measure ? TraceClock::now() : TraceClock::time_point{};
            copyPanel(q.panel,p[q.panel],q.back,screens[q.panel],q.damage,partial);
            if (measure) { copyEnd = TraceClock::now(); copyUs = workUs(copyStart, copyEnd); }
        }, [&](const Flip::Plan& q) {
            errno=0;
            int rc=drmModePageFlip(fd,p[q.panel].crtc,p[q.panel].buf[q.back].fb,
                                   DRM_MODE_PAGE_FLIP_EVENT,reinterpret_cast<void*>(static_cast<uintptr_t>(q.ticket)));
            if (!rc) {
                traceFirstAccepted(q.panel,q.ticket);
                duoTrace.submit(q.panel, copyUs, measure ? workUs(copyEnd,TraceClock::now()) : 0,
                    measure ? damagePixels(q.damage) : 0);
                submitted=true;
                return 0;
            }
            const int e=errnoOf(rc);
            return e ? e : EIO;
        }, 1); // Queue the native/touch lower lane before the costly rotated top copy.
        if (r==Flip::Result::requiresDrain) {
            homeDisabled=true;
            ++failedFlips;
            displayLog("independent Home submission refused; reverting only after queued flips drain");
        } else if (submitted) homeOutcome=Outcome::queued;
        else if (r==Flip::Result::busy) {
            // A free dirty lane encountered EBUSY/EAGAIN; otherwise its
            // staged damage is waiting for an already queued CRTC event.
            homeOutcome=homeHasWork() ? Outcome::retry : Outcome::waiting;
        } else homeOutcome=Outcome::idle;
        return submitted;
    }

	bool Display::present(const uint32_t* const screens[2], const Damage dmg[2], bool homeDamageTrial)
	{
		submitted = false;
		if (fd < 0 || pending || qtDiagnostic || !leaveHome(false)) return false;
		bool any = false;
        const bool returning = originalReturnPending;
        const bool original = menuOwnsLeased && isolateOriginalMenu && leased == 0 &&
            originalPanel.buf[0].fb && originalPanel.buf[1].fb;
        if (returning) {
            if (originalReturnAttempted || originalReturnSequence >= (UINTPTR_MAX >> 3) - 1) return false;
            originalReturnAttempted = true;
        }
		for (int s = 0; s < 2; s++)
		{
			if (panelLeased(s) || (original && s != 0)) continue;
			Panel& pn = original ? originalPanel : p[s];
			// the hidden buffer missed what changed since it was shown: this frame's part and the last frame's
			int back = pn.front ^ 1;
			Damage d = dmg[s];
			d.add(pn.missed[back]);
			pn.missed[back] = Damage();
            d.x0 = std::max(d.x0, 0); d.y0 = std::max(d.y0, 0);
            d.x1 = std::min(d.x1, canvasW[s]); d.y1 = std::min(d.y1, H);
            if (d.empty()) continue;
            const bool measure = duoTrace.measuring();
            const auto copyStart = measure ? TraceClock::now() : TraceClock::time_point{};
            copyPanel(s,pn,back,screens[s],d,homeDamageTrial);
            const auto copyEnd = measure ? TraceClock::now() : TraceClock::time_point{};
            const Buf& bf=pn.buf[back];
			pn.missed[pn.front].add(dmg[s]);	// the buffer going hidden misses this frame (and a repaint asked for: colours)
            // Retained return requires the first fresh frame on each CRTC. Use separate non-recycled
            // cookies (low bits 3, versus Home scheduler's 1/2), never generic legacy pending.
            const uintptr_t token = returning ? (++originalReturnSequence << 3) | (uintptr_t(s) << 2) | 3u : 0;
            void* cookie = returning ? reinterpret_cast<void*>(token) : static_cast<void*>(&pending);
            errno=0;
            const int flipRc=drmModePageFlip(fd, p[s].crtc, bf.fb, DRM_MODE_PAGE_FLIP_EVENT, cookie);
            if (flipRc == 0)
			{
                traceFirstAccepted(s,reinterpret_cast<uintptr_t>(cookie));
				duoTrace.submit(s, measure ? workUs(copyStart,copyEnd) : 0,
					measure ? workUs(copyEnd,TraceClock::now()) : 0, measure ? damagePixels(d) : 0);
				pending++;
				pn.front = back;
				any = true;
				submitted = true;
                if (original) isolatedOriginalPresented = true;
                if (returning) {
                    originalReturnTicket[s] = token;
                    originalReturnSubmitted |= 1u<<s;
                }
			}
            else if (returning)
            {
                // Both paired flags must be accepted before retaining KMS.
                // Never mix an in-flight return flip with a fallback modeset.
                const int e=errnoOf(flipRc);
                if (duoGameReturn && s==0) duoUpperFlipError=e;
                displayLog("duo-latency event=return-flip-refused panel=%s errno=%d",s ? "bottom" : "top",e);
                ++failedFlips;
                pn.missed[back].add(d);
                pn.transformedValid[back] = false;
            }
			else
			{
				// no flip (lost master, a modeset in the way): put the buffer up directly. The master taken again first:
				// opened while the menu before it still played its shutdown animation (a restart), the wait in open()
				// (1 s) ran out, and without the master every flip and every modeset failed: the panels kept the old
				// picture while frames were drawn for nobody (the first-boot arrival "froze", 2026-10-27)
				failedFlips++;
				pn.transformedValid[0] = pn.transformedValid[1] = false;
				drmSetMaster(fd);
				if (!setCrtc(s, bf.fb, "flip fallback")) failedSets++;
				else {
                    submitted = true;
                    traceFirstModeset(s);
                    if (original) isolatedOriginalPresented = true;
                }
				pn.front = back;
			}
		}
		return any;
	}

    void Display::traceDuoDisplayComplete(unsigned lane, unsigned sec, unsigned usec, unsigned sequence)
    {
        if (usec >= 1000000) return;
        duoTrace.complete(lane, uint64_t(sec) * 1000000 + usec, sequence,
            [](DuoDisplayTrace::View view, unsigned lane, const DuoDisplayTrace::Sample& stats) {
                const char* kind = view == DuoDisplayTrace::View::independentHome ? "home-independent" :
                    view == DuoDisplayTrace::View::independentLibrary ? "library-independent" :
                    view == DuoDisplayTrace::View::pairedLibrary ? "library-paired" :
                    view == DuoDisplayTrace::View::settings ? "settings-paired" : "home-paired";
                displayLog("duo-flip source=drm-event view=%s panel=%s n=%u p50_ms_at_most=%u p95_ms_at_most=%u max_us=%u intervals_ge25ms=%u flips=%u idle_intervals=%u max_vblank_delta=%u compose_pair_max_us=%u panel_copy_max_us=%u panel_submit_max_us=%u source_damage_max_px=%u",
                    kind, lane == 0 ? "top" : "bottom", stats.gaps, stats.percentile(50),
                    stats.percentile(95), stats.maxUs, stats.longGap, stats.flips, stats.idleIntervals,
                    stats.maxSequenceDelta, stats.maxWork.composeUs, stats.maxWork.copyUs,
                    stats.maxWork.submitUs, stats.maxWork.sourceDamagePixels);
            });
    }

	void Display::handleEvents()
	{
		if (fd < 0) return;
		drmEventContext ev = {};
        ev.version = 3;
        // DRM user_data is opaque: never dereference an independent cookie.
        // Thread-local owner is used only during this synchronous dispatch.
        static thread_local Display* dispatch=nullptr;
        Display* previous=dispatch;
        dispatch=this;
        static const auto route=+[](int fd, unsigned sequence, unsigned sec, unsigned usec, unsigned crtc, void* data) {
            Display* owner=dispatch;
            if(!owner || owner->fd!=fd) return;
            if(owner->qtDiagnostic) {
                const auto cookie=reinterpret_cast<uintptr_t>(data);
                if(owner->qtFlip.complete(cookie,crtc))
                    flipDone(fd,0,0,0,&owner->pending);
                return; // no legacy or unknown callback can admit this frame
            }
            if (data==&owner->pending || data==&owner->lightWaiting) {
                if (data == &owner->pending && owner->originalReturnPending) return;
                if (owner->duoTrace.enabled && data == &owner->pending) {
                    if (crtc) {
                        for (unsigned s = 0; s < 2; ++s) {
                            if (crtc == owner->p[s].crtc) {
                                owner->traceFirstAck(s,reinterpret_cast<uintptr_t>(data),sec,usec,sequence);
                                owner->traceDuoDisplayComplete(s, sec, usec, sequence);
                            }
                        }
                    } else {
                        if (owner->firstPresentTrace.active()) {
                            owner->firstPresentTrace.reset();
                            displayLog("duo-latency event=first-present-unavailable reason=paired-crtc-identity-missing");
                        }
                        owner->duoTrace.reset();
                        if (!owner->reportedMissingTraceCrtc) {
                            owner->reportedMissingTraceCrtc = true;
                            displayLog("duo-flip paired trace unavailable: no CRTC identity in callbacks");
                        }
                    }
                }
                flipDone(fd,0,0,0,data);
                return;
            }
            const uint64_t cookie=reinterpret_cast<uintptr_t>(data);
            if (owner->duoFbneoTicket && cookie==owner->duoFbneoTicket) {
                if (crtc!=owner->p[1].crtc) return; // no unknown/wrong CRTC admission
                owner->duoFbneoTicket=0;
                owner->duoFbneoAck=owner->duoFbneoSequence;
                owner->duoFbneoSequence=0;
                flipDone(fd,0,0,0,&owner->pending);
                return;
            }
            if (owner->duoGbadsTicket && cookie==owner->duoGbadsTicket) {
                if(crtc!=owner->p[1].crtc) return; // exact DP-1, never guessed
                owner->duoGbadsAck=owner->duoGbadsTicket;
                owner->duoGbadsTicket=0;
                flipDone(fd,0,0,0,&owner->pending);
                return;
            }
            if ((cookie&3u) == 3u) {
                const unsigned panel = (cookie >> 2) & 1u;
                if (owner->originalReturnPending && owner->originalReturnTicket[panel] == cookie &&
                    (crtc == owner->p[panel].crtc || (!crtc && !owner->duoGameReturn))) {
                    owner->originalReturnTicket[panel] = 0;
                    owner->originalReturnAcknowledged |= 1u<<panel;
                    owner->traceFirstAck(panel,cookie,sec,usec,sequence);
                    if (owner->duoTrace.enabled)
                        displayLog("duo-latency event=return-vblank panel=%s seq=%u drm_us=%" PRIu64,
                            panel ? "bottom" : "top", sequence, uint64_t(sec)*1000000+usec);
                    flipDone(fd,0,0,0,&owner->pending);
                }
                return;
            }
            const unsigned lane=(cookie&3u)-1u;
            if (owner->homeActive && lane<2 && (!crtc || crtc==owner->p[lane].crtc) &&
                owner->homeFlip.completed(lane,cookie) && owner->duoTrace.enabled) {
                owner->traceFirstAck(lane,cookie,sec,usec,sequence);
                owner->traceDuoDisplayComplete(lane, sec, usec, sequence);
            }
        };
        ev.page_flip_handler2=route;
        ev.page_flip_handler=[](int fd, unsigned f, unsigned s, unsigned us, void* data) {
            route(fd,f,s,us,0,data);
        };
        drmHandleEvent(fd, &ev);
        dispatch=previous;
	}

	// the display controller's interrupts so far (/proc/interrupts: fe040000.vop, all CPUs), -1 if not found
	static long long vopIrqs()
	{
		FILE* f = fopen("/proc/interrupts", "r");
		if (!f) return -1;
		char line[512];
		long long n = -1;
		while (fgets(line, sizeof line, f))
		{
			if (!strstr(line, "fe040000.vop")) continue;
			char* q = strchr(line, ':');
			if (!q) break;
			n = 0;
			for (q++;;) { char* e; long long v = strtoll(q, &e, 10); if (e == q) break; n += v; q = e; }
			break;
		}
		fclose(f);
		return n;
	}

	long long Display::vopIrqCount() { return vopIrqs(); }

	long Display::stormCheck()
	{
		if (fd < 0 || leased >= 0 || originalReturnPending || !leaveHome(true)) return -1;
		long long a = vopIrqs();
		if (a < 0) return -1;
		usleep(200000);
		long long rate = (vopIrqs() - a) * 5;
		static const long MIN = getenv("BANANA_STORM_MIN") ? atol(getenv("BANANA_STORM_MIN")) : 20000;	// (tests: 0 forces it)
		if (rate < MIN) return -1;	// calm: two panels' vblanks and flips are ~120 a second
		for (int s = 0; s < 2; s++) setCrtc(s, 0, "storm check off");
		usleep(50000);
		restore();
		a = vopIrqs();
		usleep(200000);
		long after = (long)((vopIrqs() - a) * 5);
		fprintf(stderr, "banana-ui: display interrupt storm (%lld a second): both panels off and on, %ld a second now\n", rate, after);
		return after;
	}

	int Display::lease(int s)
    {
        const auto profile=installedRetroidDisplayPolicy();
        if(profile.profile && profile.profile->sm7750) return -1; // game transport not integrated yet
		if (fd < 0 || s < 0 || s > 1 || leased >= 0 || duoLeased || originalReturnPending || !leaveHome(true) || pending || lightWaiting) return -1;
		uint32_t plane = primaryPlane(fd, p[s].crtc);
		if (!plane) return -1;
		// both screens corrected: the colour table to the game's screen before it is leased (the game draws there
		// itself; the menu's panel beside it is corrected in present()) (#74)
		const bool moved = colors.tableScreen(s) != colors.tableScreen(0);
		if (moved)
		{
			std::string e = applyColors(s);
			if (!e.empty()) displayLog("screen colours for the game's screen: %s", e.c_str());
		}
		// (and an overlay plane when there is a free one: BananaFront's pop-ups over the game; RetroArch ignores it)
		const uint32_t over = overlayPlane(fd, p[s].crtc);
		uint32_t objs[4] = { p[s].conn, p[s].crtc, plane, over }, lessee = 0;
		int l = drmModeCreateLease(fd, objs, over ? 4 : 3, 0, &lessee);	// (no CLOEXEC: the game's process inherits it)
		leasedPrimary=leasedOverlay=0;
		if (l < 0 && over) l = drmModeCreateLease(fd, objs, 3, 0, &lessee);
		else if (l >= 0) leasedOverlay=over;
		if (l >= 0) { leased = s; leasedPrimary=plane; singleLessee=lessee; }
		else if (moved) applyColors(0);
		return l;
	}

    bool Display::duoEasyRpgReady() const
    {
        if (!duoLiteGeometry() || !masterAtOpen || handOver || drmIsMaster(fd)!=1 ||
            leased>=0 || duoLeased || singleLessee || menuOwnsLeased ||
            originalReturnPending || rpgFd>=0) return false;
        auto* roster=drmModeListLessees(fd);
        if (!roster) return false;
        const bool empty=!roster->count;
        drmFree(roster);
        return empty;
    }

    int Display::leaseEasyRpg()
    {
        // The preflight must run BEFORE a lease exists. Home may have a
        // pending flip: drain it before requesting precisely the upper plane.
        if (!duoEasyRpgReady() || !leaveHome(true) || pending || lightWaiting ||
            !duoEasyRpgReady()) return -1;
        const uint32_t top=primaryPlane(fd,p[0].crtc), bottom=primaryPlane(fd,p[1].crtc);
        uint32_t objs[]={p[0].conn,p[0].crtc,top}, lessee=0;
        if (!top || !bottom || top==bottom || top==p[0].conn || top==p[0].crtc ||
            top==p[1].conn || top==p[1].crtc) return -1;
        const int candidate=drmModeCreateLease(fd,objs,3,0,&lessee);
        if (candidate<0) return -1;
        // The kernel, not a cached profile flag, establishes exact ownership.
        auto* list=drmModeGetLease(candidate);
        bool exact=list && list->count==3 && lessee && drmIsMaster(fd)==1;
        if (exact) for (auto object:objs)
            exact=exact && std::count(list->objects,list->objects+list->count,object)==1;
        if (list) drmFree(list);
        auto* roster=drmModeListLessees(fd);
        exact=exact && roster && roster->count==1 && roster->lessees[0]==lessee;
        if (roster) drmFree(roster);
        if (!exact) {
            ::close(candidate); // no guest was forked, no guest scanout exists
            if (!duoEasyRpgReady() && lessee && drmIsMaster(fd)==1)
                drmModeRevokeLease(fd,lessee); // only our just-created lessee
            if (!duoEasyRpgReady()) {
                displayLog("EasyRPG: unverified lease recovery, reopen the lessor");
                close(true); // revoke lessor before freeBuf; normal UI reopen retries
            }
            return -1;
        }
        leased=0;singleLessee=lessee;leasedPrimary=top;leasedOverlay=0;
        return candidate;
    }

    int Display::leaseNativeNds()
    {
        // Both connectors and their primaries only. BananaDS owns its original
        // native menu, so no BananaUI overlay or bottom-panel event loop.
        if (!duoLiteGeometry() || !masterAtOpen || drmIsMaster(fd)!=1 || leased>=0 || duoLeased ||
            originalReturnPending || !leaveHome(true) || pending || lightWaiting) return -1;
        const uint32_t top=primaryPlane(fd,p[0].crtc), bottom=primaryPlane(fd,p[1].crtc);
        uint32_t objs[]={p[0].conn,p[0].crtc,top,p[1].conn,p[1].crtc,bottom}, lessee=0;
        for (unsigned i=0;i<6;++i) {
            if (!objs[i]) return -1;
            for(unsigned j=0;j<i;++j) if(objs[i]==objs[j]) return -1;
        }
        const int leaseFd=drmModeCreateLease(fd,objs,6,0,&lessee);
        if(leaseFd<0) return -1;
        if(!lessee) { ::close(leaseFd); return -1; }
        leased=0; duoLeased=true; singleLessee=lessee;
        leasedPrimary=top; leasedOverlay=0;
        return leaseFd;
    }

	int Display::leaseEasyPspDuo()
    {
        const auto profile=installedRetroidDisplayPolicy();
        if(profile.profile && profile.profile->sm7750) return -1;
		if (originalReturnPending || !leaveHome(true) || pending || lightWaiting) return -1;
		if (p[0].rotation || p[1].rotation || p[0].width != p[1].width || p[0].height != p[1].height) return -1;
		if (fd<0 || leased>=0 || !p[0].conn || !p[1].conn || !p[0].crtc || !p[1].crtc ||
		    p[0].conn==p[1].conn || p[0].crtc==p[1].crtc) return -1;
		const uint32_t top=primaryPlane(fd,p[0].crtc), bottom=primaryPlane(fd,p[1].crtc);
		const uint32_t menu=overlayPlane(fd,p[0].crtc);
		if (!top || !bottom || !menu || top==bottom || top==menu || bottom==menu) return -1;
		uint32_t objs[]={p[0].conn,p[0].crtc,top,p[1].conn,p[1].crtc,bottom,menu}, lessee=0;
		const int leaseFd=drmModeCreateLease(fd,objs,7,0,&lessee);
		if (leaseFd<0) return -1;
		leased=0;
		leasedPrimary=top;
		leasedOverlay=menu;
		if (!prepareRpgMenu(leaseFd)) {
			::close(leaseFd);
			leased=-1;
			leasedPrimary=leasedOverlay=0;
			return -1;
		}
		duoLeased=true;
		return leaseFd;
	}

	bool Display::prepareRpgMenu(int leaseFd)
	{
		if (leased < 0 || p[leased].rotation || p[leased].width != W || p[leased].height != H) return false;
		rpgMenuClose();
		if (leaseFd<0 || leased<0 || !leasedOverlay || !leasedPrimary) return false;
		// Separate descriptor, same lease; never read the engine's flip events.
		rpgFd=fcntl(leaseFd,F_DUPFD_CLOEXEC,3);
		if (rpgFd<0) return false;
		drmModePlane* plane=drmModeGetPlane(rpgFd,leasedOverlay);
		bool supported=false;
		rpgAlpha=false;
		if (plane) {
			for (uint32_t i=0;i<plane->count_formats;i++) {
				if (plane->formats[i]==0x34325258) supported=true;
				if (plane->formats[i]==0x34325241) rpgAlpha=true; // ARGB8888
			}
			drmModeFreePlane(plane);
		}
		if (!supported) { rpgMenuClose(); return false; }
		return true;
	}

	bool Display::rpgMenuPresent(const uint32_t* pixels)
	{
		return rpgPresent(pixels,W,H,false);
	}

	bool Display::rpgWidgetPresent(const uint32_t* pixels,int width,int height)
	{
		return rpgPresent(pixels,width,height,true);
	}

	bool Display::rpgPresent(const uint32_t* pixels,int width,int height,bool widget)
	{
		if (rpgFd<0 || leased<0 || !pixels || width<=0 || height<=0 || width>W || height>H) return false;
		if (widget && !rpgAlpha) return false;
		const uint32_t format=widget?0x34325241:0x34325258;
		if(rpgFormat && rpgFormat!=format) rpgMenuHide();
		rpgFormat=format;
		auto zvalue=[&](uint32_t plane,uint64_t& value,uint64_t& max)->uint32_t {
			uint32_t id=0;
			drmModeObjectProperties* ps=drmModeObjectGetProperties(rpgFd,plane,DRM_MODE_OBJECT_PLANE);
			for (uint32_t i=0;ps && i<ps->count_props;i++) {
				drmModePropertyRes* pr=drmModeGetProperty(rpgFd,ps->props[i]);
				if (!pr) continue;
				if (!strcmp(pr->name,"zpos")) {
					id=pr->prop_id; value=ps->prop_values[i]; max=value;
					if (!(pr->flags & DRM_MODE_PROP_IMMUTABLE) && pr->count_values>=2)
						max=pr->values[1];
				}
				drmModeFreeProperty(pr);
			}
			if (ps) drmModeFreeObjectProperties(ps);
			return id;
		};
		if (rpgFront<0) {
			uint64_t primary=0, primaryMax=0, overlay=0, overlayMax=0;
			const uint32_t pz=zvalue(leasedPrimary,primary,primaryMax);
			const uint32_t oz=zvalue(leasedOverlay,overlay,overlayMax);
			if (pz && oz && overlay<=primary) {
				if (overlayMax<=primary || drmModeObjectSetProperty(rpgFd,leasedOverlay,DRM_MODE_OBJECT_PLANE,oz,overlayMax)) return false;
				rpgZProp=oz; rpgZOld=overlay; rpgZSet=overlayMax;
			}
		}
		int back=rpgFront==0?1:0;
		Buf& b=rpgBuf[back];
		if (!b.map) {
			drm_mode_create_dumb c={}; c.width=W; c.height=H; c.bpp=32;
			if (drmIoctl(rpgFd,DRM_IOCTL_MODE_CREATE_DUMB,&c)) return false;
			b.handle=c.handle; b.pitch=c.pitch; b.size=c.size;
			uint32_t handles[4]={b.handle}, pitches[4]={b.pitch}, offsets[4]={0};
			if (drmModeAddFB2(rpgFd,W,H,format,handles,pitches,offsets,&b.fb,0)) return false;
			drm_mode_map_dumb m={}; m.handle=b.handle;
			if (drmIoctl(rpgFd,DRM_IOCTL_MODE_MAP_DUMB,&m)) return false;
			void* map=mmap(nullptr,b.size,PROT_READ|PROT_WRITE,MAP_SHARED,rpgFd,m.offset);
			if (map==MAP_FAILED) return false;
			b.map=static_cast<uint8_t*>(map);
		}
		for (int y=0;y<height;y++) {
			auto* dst=reinterpret_cast<uint32_t*>(b.map+size_t(y)*b.pitch);
			const uint32_t* src=pixels+size_t(y)*width;
			for(int x=0;x<width;x++) dst[x]=widget?src[x]:(src[x]|0xff000000u);
		}
		if (drmModeSetPlane(rpgFd,leasedOverlay,p[leased].crtc,b.fb,0,0,0,width,height,0,0,uint32_t(width)<<16,uint32_t(height)<<16)) {
			fprintf(stderr,"RPG menu overlay: %s\n",strerror(errno));
			return false;
		}
		rpgFront=back;
		return true;
	}

	void Display::rpgMenuHide()
	{
		if (rpgFd<0) return;
		if (drmModePlane* pl=drmModeGetPlane(rpgFd,leasedOverlay)) {
			if (pl->fb_id && (pl->fb_id==rpgBuf[0].fb || pl->fb_id==rpgBuf[1].fb))
				drmModeSetPlane(rpgFd,leasedOverlay,0,0,0,0,0,0,0,0,0,0,0);
			drmModeFreePlane(pl);
		}
		for (auto& b:rpgBuf) {
			if (b.map) munmap(b.map,b.size);
			if (b.fb) drmModeRmFB(rpgFd,b.fb);
			if (b.handle) { drm_mode_destroy_dumb d={}; d.handle=b.handle; drmIoctl(rpgFd,DRM_IOCTL_MODE_DESTROY_DUMB,&d); }
			b=Buf();
		}
		if (rpgZProp) {
			drmModeObjectProperties* ps=drmModeObjectGetProperties(rpgFd,leasedOverlay,DRM_MODE_OBJECT_PLANE);
			for (uint32_t i=0;ps && i<ps->count_props;i++)
				if (ps->props[i]==rpgZProp && ps->prop_values[i]==rpgZSet)
					drmModeObjectSetProperty(rpgFd,leasedOverlay,DRM_MODE_OBJECT_PLANE,rpgZProp,rpgZOld);
			if (ps) drmModeFreeObjectProperties(ps);
		}
		rpgZProp=0; rpgFront=-1; rpgFormat=0;
	}

	void Display::rpgMenuClose()
	{
		if (rpgFd<0) return;
		rpgMenuHide();
		::close(rpgFd);
		rpgFd=-1;
		rpgAlpha=false;
	}
}
