#pragma once
// Device-specific display ownership policy. Reference-only SM7750 rows do not
// enable any output or lease and cannot be selected by environment overrides.
#include "panel_geometry.h"
#include "sm7750-owner-test.h"
#include <fstream>
#include <string>
#include <string_view>
#ifdef BANANA_SM7750_DISPLAY_QUALIFICATION
#include <fcntl.h>
#include <sys/stat.h>
#include <sys/utsname.h>
#include <unistd.h>
#endif

namespace banana
{
	struct RetroidDisplayMode {
		std::string_view connector;
		PanelGeometry geometry;
	};
	struct RetroidDisplayProfile {
		std::string_view image, primary, alternatePrimary;
		RetroidDisplayMode top, bottom;
		bool allowModeset, allowLease, needsLiteReprobe, sm7750;
	};
	inline constexpr RetroidDisplayProfile retroidDisplayProfiles[] = {
		{"duolite","retroidpocket,duolite","",{"DSI-1",{1080,1920,270}},{"DP-1",{1280,960,0}},true,true,true,false},
		{"retroid-duo","retroidpocket,duo","retroidpocket,rpduo",{"DSI-1",{1080,1920,270}},{"DSI-2",{1280,960,0}},false,false,false,true},
		{"retroid-duo-lite-plus","retroidpocket,duo-lite-plus","",{"DSI-1",{1080,1920,270}},{"DSI-2",{1280,960,0}},false,false,false,true}
	};

	constexpr bool hasRetroidPrimary(const RetroidDisplayProfile& p, std::string_view compatible)
	{
		return !compatible.empty() && (compatible == p.primary || compatible == p.alternatePrimary);
	}
	constexpr std::string_view firstRetroidDtCompatible(std::string_view property)
	{
		const auto end = property.find('\0');
		return end == property.npos ? std::string_view{} : property.substr(0, end);
	}

	// Presentation is narrower than the initial panel admission. Never infer
	// the secondary Plus-compatible entry is authorization for the Duo.
	constexpr bool exactSm7750PresentationDt(std::string_view image,std::string_view property)
	{
		constexpr char duo[] = "retroidpocket,duo\0qcom,eliza\0";
		constexpr char plus[] = "retroidpocket,duo-lite-plus\0retroidpocket,duo\0qcom,eliza\0";
		return image=="retroid-duo" ? property == std::string_view(duo,sizeof duo - 1) :
		       image=="retroid-duo-lite-plus" && property == std::string_view(plus,sizeof plus - 1);
	}

	struct RetroidDisplayPolicy {
		const RetroidDisplayProfile* profile = nullptr;
		bool retroid = false, qualified = false, bfQualified = false, presentationQualified = false, ownerTest = false;
		constexpr bool sm7750PresentationReady() const { return sm7750Ready() && (presentationQualified || ownerTest); }
		constexpr bool sm7750BananaFrontReady() const { return sm7750Ready() && (bfQualified || ownerTest); }
		constexpr bool sm7750Ready() const { return profile && profile->sm7750 && (qualified || ownerTest); }
		constexpr bool allowModeset() const { return !retroid || (profile && profile->allowModeset) || sm7750Ready(); }
		constexpr bool allowLease() const { return !retroid || (profile && profile->allowLease) || sm7750Ready(); }
	};
	inline constexpr RetroidDisplayPolicy classifyRetroidDisplay(std::string_view image, std::string_view primary)
	{
		bool candidate = primary.substr(0, 14) == "retroidpocket," ||
			primary == "qcom,eliza" || image == "duo" || image == "duolite-plus";
		for (auto& p : retroidDisplayProfiles) {
			const bool identity = hasRetroidPrimary(p, primary);
			if (p.image == image && identity) return {&p, true};
			candidate = candidate || p.image == image || identity;
		}
		return {nullptr, candidate};
	}

	// Keep this mode selector independent of legacy DRM policy. DRM clocks
	// are in kHz; totals are complete lines and frames. No interlace,
	// doublescan or multi-scan mode is accepted at qualification.
	// The first external-SD qualification must not start an emulator that
	// may seize both panels or drop back to a non-leased DRM master.
	constexpr bool sm7750LeaseLauncher(std::string_view run, bool ownerTest = false)
	{
		constexpr std::string_view prefix = "/usr/libexec/banana/run-retroarch ";
		if (run.substr(0,prefix.size()) != prefix) return false;
		run.remove_prefix(prefix.size());
		const auto sep = run.find(' ');
		if (sep == run.npos || run.substr(sep) != " %ROM%") return false;
		const auto core = run.substr(0,sep);
		return core=="gambatte" || core=="gpsp" || core=="mgba" || core=="fceumm" ||
		    core=="banananes" || core=="snes9x" || core=="bananasnes" || core=="genesis_plus_gx" ||
		    core=="picodrive" || (ownerTest &&
            (core=="dosbox_pure" || core=="vice_x64sc" || core=="bluemsx" || core=="fuse" || core=="mupen64plus_next" || core=="fbneo" || core=="fake08" || core=="mednafen_ngp" || core=="mednafen_pce_fast" || core=="mednafen_wswan" || core=="kairo98" || core=="pcsx_rearmed" || core=="swanstation"));
	}

	constexpr bool sm7750InitialTiming(PanelGeometry required, int width, int height,
		int clockKhz, int htotal, int vtotal, bool distorted, unsigned vscan)
	{
		if (distorted || vscan > 1 || width != required.physicalW || height != required.physicalH ||
		    clockKhz <= 0 || htotal < width || vtotal < height) return false;
		const int64_t pixels = int64_t(htotal) * vtotal;
		const int64_t clock = int64_t(clockKhz) * 1000000;
		return 59500 * pixels <= clock && clock <= 60500 * pixels;
	}

#ifdef BANANA_SM7750_DISPLAY_QUALIFICATION
	inline bool exactProtectedMarker(const char* path, std::string_view expected)
	{
		int fd = open(path, O_RDONLY | O_CLOEXEC | O_NOFOLLOW | O_NONBLOCK);
		if (fd < 0) return false;
		struct stat st {};
		char buf[512];
		const ssize_t n = fstat(fd,&st) == 0 && S_ISREG(st.st_mode) && st.st_uid == 0 &&
		    !(st.st_mode & 0022) && st.st_size == int64_t(expected.size()) ?
		    read(fd,buf,sizeof buf) : -1;
		close(fd);
		return n == int64_t(expected.size()) && std::string_view(buf,(size_t)n) == expected;
	}
#endif

	inline RetroidDisplayPolicy installedRetroidDisplayPolicy(
		const char* boardPath = "/etc/banana/board",
		const char* dtPath = "/proc/device-tree/compatible",
		const char* fallback = "/sys/firmware/devicetree/base/compatible")
	{
		std::string image, property;
		if (std::ifstream file{boardPath}; file) std::getline(file, image);
		while (!image.empty() && (image.back() == '\r' || image.back() == '\n')) image.pop_back();
		auto getProperty = [](const char* path) -> std::string {
			if (!path) return {};
			std::ifstream file(path, std::ios::binary);
			char bytes[512];
			file.read(bytes, sizeof bytes);
			return std::string(bytes, file.gcount());
		};
		property = getProperty(dtPath);
		if (property.empty()) property = getProperty(fallback);
		const auto primary = firstRetroidDtCompatible(property);
		auto policy = classifyRetroidDisplay(image, primary);
        policy.ownerTest = exactSm7750PresentationDt(image,property) && sm7750owner::admitted(image);
#ifdef BANANA_SM7750_DISPLAY_QUALIFICATION
		// Neither stamp is created by this adapter. A future external-SD
		// recipe must generate the static receipt after per-device review;
		// init must generate the transient stamp only after exact verified
		// kernel/firmware preload for this boot. Do not replace with env vars.
		struct utsname u {};
		if (policy.profile && policy.profile->sm7750 && uname(&u) == 0) {
			const std::string expected = "sm7750-display-v1 " + image + " " +
				std::string(primary) + " " + u.release + "\n";
			policy.qualified = exactProtectedMarker("/etc/banana/sm7750-display-qualified",expected) &&
				exactProtectedMarker("/run/banana/sm7750-preload-verified",expected);
			// Not written by any recipe here. First visual scanout and
			// live callback/lease proof are separate from basic KMS readout.
			const std::string pExpected = "sm7750-presentation-v1 " + image + " " +
				std::string(primary) + " " + u.release + "\n";
			policy.presentationQualified = policy.qualified && exactSm7750PresentationDt(image,property) &&
				exactProtectedMarker("/etc/banana/sm7750-presentation-qualified",pExpected);
#ifdef BANANA_SM7750_BF_QUALIFICATION
			const std::string bfExpected = "sm7750-bananafront-v1 " + image + " " +
				std::string(primary) + " " + u.release + "\n";
			policy.bfQualified = policy.qualified &&
				exactProtectedMarker("/etc/banana/sm7750-bananafront-qualified",bfExpected);
#endif
		}
#endif
		return policy;
	}

	struct RetroidDisplayWitness {
		std::string_view connector;
		PanelGeometry geometry;
		uint32_t connectorId, crtc;
	};
	inline constexpr bool validRetroidDisplayTopology(const RetroidDisplayProfile& p,
		const RetroidDisplayWitness& top, const RetroidDisplayWitness& bottom)
	{
		auto matches = [](const RetroidDisplayMode& expected, const RetroidDisplayWitness& current) {
			return current.connectorId && current.crtc && current.connector == expected.connector &&
				current.geometry.physicalW == expected.geometry.physicalW &&
				current.geometry.physicalH == expected.geometry.physicalH &&
				current.geometry.rotation == expected.geometry.rotation;
		};
		return top.connectorId != bottom.connectorId && top.crtc != bottom.crtc &&
			matches(p.top, top) && matches(p.bottom, bottom);
	}
}
