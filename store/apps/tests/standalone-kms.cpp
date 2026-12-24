#include <cassert>
#include <cstdarg>
#include <map>
#ifdef BANANA_TEST_LEGACY_HEADER
#include BANANA_TEST_LEGACY_HEADER
#else
#include "../standalone-kms.h"
#endif

// Exercise the actual Display::open/present path while replacing only the
// Linux kernel boundary. No /dev nodes, physical display or game data used.
namespace {
constexpr int device = 719;
enum Profile { Lite, NativeFirst, Rgds, Plus, WrongModes, WrongCrtc, WrongPitch };
Profile profile;
struct Fb {
	uint32_t w, h, pitch;
	uint8_t *data = nullptr;
};
std::map<uint32_t, Fb> buffers;
std::map<uint32_t, uint32_t> connectors;
std::vector<uint32_t> restored;
unsigned next = 0;
constexpr uint32_t pad = 0xD7D7D7D7;
bool legacy() { return profile == Rgds || profile == Plus; }
void reset(Profile p, const char *board)
{
	setenv("BANANA_BOARD", board, 1);
	profile = p;
	buffers.clear();
	connectors.clear();
	restored.clear();
	next = 0;
}
uint32_t at(const Fb &f, int x, int y)
{
	return reinterpret_cast<const uint32_t *>(f.data + (size_t)y * f.pitch)[x];
}
void checkPadding(const Fb &f, uint32_t expected)
{
	for (uint32_t y = 0; y < f.h; ++y)
		for (uint32_t x = f.w; x < f.pitch / sizeof(uint32_t); ++x)
			assert(at(f, x, y) == expected);
}
}

extern "C" int __wrap_open(const char *path, int flags, ...)
{
	assert(!strcmp(path, "/dev/dri/card0") && (flags & O_RDWR));
	return device;
}
extern "C" int __wrap_close(int fd)
{
	assert(fd == device);
	return 0;
}
extern "C" void *__real_mmap(void *, size_t, int, int, int, off_t);
extern "C" void *__wrap_mmap(void *, size_t size, int prot, int, int fd, off_t offset)
{
	assert(fd == device && buffers.count(offset));
	auto &f = buffers.at(offset);
	f.data = static_cast<uint8_t *>(__real_mmap(nullptr, size, prot, MAP_PRIVATE | MAP_ANONYMOUS, -1, 0));
	return f.data;
}
extern "C" int __wrap_ioctl(int fd, unsigned long req, ...)
{
	assert(fd == device);
	va_list ap;
	va_start(ap, req);
	void *data = va_arg(ap, void *);
	va_end(ap);
	if (req == DRM_IOCTL_SET_MASTER || req == DRM_IOCTL_DROP_MASTER) return 0;
	if (req == DRM_IOCTL_MODE_GETRESOURCES) {
		auto &r = *static_cast<drm_mode_card_res *>(data);
		r.count_connectors = legacy() ? 2 : 3;
		r.count_crtcs = r.count_connectors;
		if (r.connector_id_ptr) {
			auto *conn = reinterpret_cast<uint32_t *>(r.connector_id_ptr);
			conn[0] = 12; conn[1] = 11; // Bottom is enumerated first.
			if (!legacy()) conn[2] = 13; // Foreign connector, never presented.
		}
		if (r.crtc_id_ptr) {
			auto *c = reinterpret_cast<uint32_t *>(r.crtc_id_ptr);
			c[0] = 111; c[1] = 112;
			if (!legacy()) c[2] = 113;
		}
		return 0;
	}
	if (req == DRM_IOCTL_MODE_GETCONNECTOR) {
		auto &c = *static_cast<drm_mode_get_connector *>(data);
		const bool top = c.connector_id == 11;
		const bool foreign = c.connector_id == 13;
		c.connection = DRM_MODE_CONNECTED;
		c.connector_type = (legacy() || top) ? DRM_MODE_CONNECTOR_DSI : (foreign ? 11 : 10);
		c.connector_type_id = legacy() && top ? 2 : 1;
		c.encoder_id = c.connector_id;
		c.count_modes = !legacy() && top ? 2 : 1;
		if (!c.modes_ptr) return 0;
		auto *m = reinterpret_cast<drm_mode_modeinfo *>(c.modes_ptr);
		m[0].hdisplay = legacy() ? (profile == Plus ? 640 : 1024) : (top ? (profile == NativeFirst ? 1080 : 720) : 1280);
		m[0].vdisplay = legacy() ? (profile == Plus ? 480 : 768) : (top ? (profile == NativeFirst ? 1920 : 1280) : 960);
		if (c.count_modes == 2) {
			m[1].hdisplay = profile == WrongModes ? 1000 : 1080;
			m[1].vdisplay = 1920;
		}
		return 0;
	}
	if (req == DRM_IOCTL_MODE_GETENCODER) {
		auto &e = *static_cast<drm_mode_get_encoder *>(data);
		e.crtc_id = profile == WrongCrtc ? 111 : e.encoder_id + 100;
		return 0;
	}
	if (req == DRM_IOCTL_MODE_GETCRTC) {
		auto &c = *static_cast<drm_mode_crtc *>(data);
		c.mode_valid = 1;
		c.fb_id = 500 + c.crtc_id;
		if (!legacy()) {
			c.mode.hdisplay = c.crtc_id == 111 ? 1080 : 1280;
			c.mode.vdisplay = c.crtc_id == 111 ? 1920 : 960;
			c.mode.vrefresh = 59;
		}
		return 0;
	}
	if (req == DRM_IOCTL_MODE_CREATE_DUMB) {
		auto &d = *static_cast<drm_mode_create_dumb *>(data);
		d.handle = ++next;
		d.pitch = d.width * 4 + (legacy() ? 0 : 32);
		if (profile == WrongPitch) d.pitch = 4;
		d.size = (uint64_t)d.pitch * d.height;
		buffers.emplace(next, Fb{d.width,d.height,d.pitch});
		return 0;
	}
	if (req == DRM_IOCTL_MODE_ADDFB) {
		auto &f = *static_cast<drm_mode_fb_cmd *>(data);
		assert(f.width == buffers.at(f.handle).w && f.height == buffers.at(f.handle).h);
		f.fb_id = f.handle;
		return 0;
	}
	if (req == DRM_IOCTL_MODE_MAP_DUMB) {
		auto &m = *static_cast<drm_mode_map_dumb *>(data);
		m.offset = m.handle;
		return 0;
	}
	if (req == DRM_IOCTL_MODE_SETCRTC) {
		auto &c = *static_cast<drm_mode_crtc *>(data);
		const auto conn = *reinterpret_cast<uint32_t *>(c.set_connectors_ptr);
		assert(c.count_connectors == 1 && c.crtc_id == conn + 100);
		if (c.fb_id >= 500) restored.push_back(conn);
		else {
#ifndef BANANA_TEST_LEGACY_HEADER
			if (!legacy()) assert(c.mode.vrefresh == 59);
#endif
			connectors[conn] = c.fb_id;
		}
		return 0;
	}
	if (req == DRM_IOCTL_MODE_RMFB || req == DRM_IOCTL_MODE_DESTROY_DUMB) return 0;
	assert(false);
	return -1;
}

int main()
{
	std::string error;
	reset(Lite, "duolite");
	{
		banana::Display display;
		assert(display.open("DSI-2", error));
#ifdef BANANA_TEST_LEGACY_HEADER
		// This is the exact old application shim, not a reimplemented model.
		assert(display.width() == 720 && display.height() == 1280);
		printf("Legacy reproduced: incorrect 720x1280 shared canvas for 1280x960 DP-1 and portrait DSI-1\n");
#else
		assert(display.width() == 1280 && display.height() == 960 && display.lowerTouchOnly());
		assert(buffers.size() == 4);
		std::vector<uint32_t> top(1280 * 960), bottom(top.size());
		for (int y = 0; y < 960; ++y)
			for (int x = 0; x < 1280; ++x) {
				top[(size_t)y * 1280 + x] = 1u + (x > 640 ? 1 : 0) + (y > 480 ? 2 : 0);
				bottom[(size_t)y * 1280 + x] = 0x24000000u | (uint32_t)y;
			}
		for (auto &[id, f] : buffers) memset(f.data, 0xd7, f.pitch * f.h);
		const uint32_t *screens[2] = {top.data(), bottom.data()};
		for (int flip = 0; flip < 2; ++flip) {
			display.present(screens);
			assert(connectors.size() == 2 && !connectors.count(13));
			const auto &upper = buffers.at(connectors.at(11));
			const auto &lower = buffers.at(connectors.at(12));
			assert(upper.w == 1080 && upper.h == 1920 && lower.w == 1280 && lower.h == 960);
			assert(at(upper, 0, 1679) == 1 && at(upper, 0, 240) == 2);
			assert(at(upper, 1079, 1679) == 3 && at(upper, 1079, 240) == 4);
			assert(at(upper, 500, 1680) == 0 && at(upper, 500, 239) == 0);
			for (int y = 0; y < 960; ++y)
				assert(!memcmp(lower.data + (size_t)y * lower.pitch, bottom.data() + (size_t)y * lower.w, lower.w * 4));
			checkPadding(upper, pad);
			checkPadding(lower, pad);
		}
#endif
	}
#ifdef BANANA_TEST_LEGACY_HEADER
	reset(NativeFirst, "duolite");
	{
		banana::Display display;
		assert(display.open("DSI-2", error));
		assert(display.width() == 1080 && display.height() == 1920);
		std::vector<uint32_t> top(1080 * 1920), bottom(top.size());
		for (int y = 0; y < 1920; ++y)
			std::fill_n(top.data() + y * 1080, 1080, 1u + y);
		const uint32_t *screens[2] = {top.data(), bottom.data()};
		display.present(screens);
		const auto &upper = buffers.at(connectors.at(11));
		assert(upper.pitch > upper.w * 4);
		// Raw memcpy walks into the padding after the first row, and the
		// unrotated canvas is passed straight to portrait scanout.
		assert(at(upper, 1080, 0) == 2 && at(upper, 1079, 1) == 3);
		puts("Legacy reproduced at native mode: writes next row into framebuffer padding; no portrait transform");
	}
#else
	assert((restored == std::vector<uint32_t>{11, 12}));
	for (auto [variant, board] : {std::pair{Rgds,"rgds"}, std::pair{Plus,"rgds-plus"}}) {
		reset(variant, board);
		banana::Display display;
		assert(display.open("DSI-2", error) && !display.lowerTouchOnly());
		const size_t size = (size_t)display.width() * display.height();
		std::vector<uint32_t> top(size, 0x112233), bottom(size, 0x334455);
		const uint32_t *screens[2] = {top.data(), bottom.data()};
		display.present(screens);
		assert(!memcmp(buffers.at(connectors.at(11)).data,top.data(),size*4));
		assert(!memcmp(buffers.at(connectors.at(12)).data,bottom.data(),size*4));
	}
	for (auto variant : {WrongModes, WrongCrtc, WrongPitch}) {
		reset(variant, "duolite");
		{ banana::Display display; assert(!display.open("DSI-2", error)); }
		assert(connectors.empty() && restored.empty());
	}
	puts("PASS: exact Lite connector/mode admission, 270-degree asymmetric corners, native bottom and both strides, restore, RG DS and Plus parity");
#endif
}
