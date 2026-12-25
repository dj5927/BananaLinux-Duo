################################################################################
# Exact GPL legacy DuckStation, nonbootable package-only candidate.
################################################################################
BANANA_DUCKSTATION_LEGACY_VERSION = bfa792ddbff11c102521124f235ccb310cac6e6a
BANANA_DUCKSTATION_LEGACY_SITE = $(call github,stenzek,duckstation,$(BANANA_DUCKSTATION_LEGACY_VERSION))
BANANA_DUCKSTATION_LEGACY_LICENSE = GPL-3.0 (selected dual-license option), MIT, BSD-2-Clause, BSD-3-Clause, Apache-2.0, LGPL-2.1, Zlib, public domain; exact bundled notice review remains required
BANANA_DUCKSTATION_LEGACY_LICENSE_FILES = LICENSE \
	data/resources/fonts/LICENSE.txt \
	dep/biscuit/LICENSE.md \
	dep/cpuinfo/LICENSE \
	dep/cpuinfo/deps/clog/LICENSE \
	dep/cubeb/LICENSE \
	dep/discord-rpc/LICENSE \
	dep/fast_float/LICENSE-APACHE \
	dep/fast_float/LICENSE-MIT \
	dep/fmt/LICENSE.rst \
	dep/glad/include/glad.h \
	dep/glad/include/glad_egl.h \
	dep/glad/include/khrplatform.h \
	dep/glslang/LICENSE.txt \
	dep/googletest/LICENSE \
	dep/gsl/LICENSE \
	dep/imgui/LICENSE.txt \
	dep/libchdr/LICENSE.txt \
	dep/lzma/LICENSE \
	dep/minizip/include/unzip.h \
	dep/minizip/include/zip.h \
	dep/rainterface/LICENSE \
	dep/rapidjson/license.txt \
	dep/rcheevos/LICENSE \
	dep/reshadefx/LICENSE.md \
	dep/simpleini/LICENCE.txt \
	dep/soundtouch/COPYING.TXT \
	dep/spirv-cross/LICENSE \
	dep/stb/include/stb_image.h \
	dep/stb/include/stb_image_resize.h \
	dep/stb/include/stb_image_write.h \
	dep/vixl/LICENCE \
	dep/vulkan/include/vulkan/vk_mem_alloc.h \
	dep/vulkan/include/vulkan/vulkan_core.h \
	dep/xbyak/COPYRIGHT \
	dep/xxhash/LICENSE \
	dep/zlib/include/zlib.h \
	dep/zstd/LICENSE \
	dep/zydis/LICENSE \
	dep/zydis/dependencies/zycore/LICENSE
BANANA_DUCKSTATION_LEGACY_DEPENDENCIES = libcurl sdl2 libdrm libegl libgles libgbm host-pkgconf
BANANA_DUCKSTATION_LEGACY_SUPPORTS_IN_SOURCE_BUILD = NO
BANANA_DUCKSTATION_LEGACY_INSTALL_TARGET = NO
BANANA_DUCKSTATION_LEGACY_INSTALL_STAGING = NO

# Exact existing GPL RG DS patch; new guard is applied second. Never import a
# donor runtime, old Mali module, Android code, or proprietary AppImage.
define BANANA_DUCKSTATION_LEGACY_APPLY_DUO_PATCHES
	echo '1320e128a4283dd4477cba102bdaad3b4a093f1bf37f5a033105dd465f011584  $(BR2_EXTERNAL_BANANA_PATH)/../system/duckstation/duckstation-banana.patch' | sha256sum -c -
	patch --batch -d $(@D) -p1 < $(BR2_EXTERNAL_BANANA_PATH)/../system/duckstation/duckstation-banana.patch
	patch --batch -d $(@D) -p1 < $(BR2_EXTERNAL_BANANA_PATH)/package/banana-duckstation-legacy/duo-owner-guard.diff
endef
BANANA_DUCKSTATION_LEGACY_POST_PATCH_HOOKS += BANANA_DUCKSTATION_LEGACY_APPLY_DUO_PATCHES

BANANA_DUCKSTATION_LEGACY_CONF_OPTS = -DBUILD_QT_FRONTEND=OFF -DBUILD_NOGUI_FRONTEND=ON \
	-DBUILD_REGTEST=OFF -DBUILD_SHARED_LIBS=OFF -DENABLE_CUBEB=OFF \
	-DENABLE_DISCORD_PRESENCE=OFF -DENABLE_CHEEVOS=OFF -DENABLE_OPENGL=ON \
	-DENABLE_VULKAN=OFF -DUSE_X11=OFF -DUSE_WAYLAND=OFF -DUSE_EGL=ON \
	-DUSE_DRMKMS=ON -DUSE_FBDEV=OFF -DUSE_EVDEV=OFF -DUSE_DBUS=OFF \
	-DUSE_SDL2=ON -DCMAKE_SKIP_RPATH=ON -DCMAKE_POLICY_VERSION_MINIMUM=3.10

BANANA_DUCKSTATION_LEGACY_BUILD_OPTS = --target duckstation-nogui

# Staging a non-launchable ELF must not admit config, ROM or hardware access.
# This extra early-main patch is only applied for the explicit install variant.
ifneq ($(filter y,$(BR2_PACKAGE_BANANA_DUCKSTATION_LEGACY_PRIVATE_CANDIDATE_INSTALL) $(BR2_BANANA_SM7750_SA_SOURCE_WITNESS)),)
define BANANA_DUCKSTATION_LEGACY_PRIVATE_MAIN_GUARD
	patch --batch --fuzz=0 -d $(@D) -p1 < $(BR2_EXTERNAL_BANANA_PATH)/package/banana-duckstation-legacy/private-install-main-guard.diff
endef
BANANA_DUCKSTATION_LEGACY_POST_PATCH_HOOKS += BANANA_DUCKSTATION_LEGACY_PRIVATE_MAIN_GUARD
endif
ifeq ($(BR2_PACKAGE_BANANA_DUCKSTATION_LEGACY_PRIVATE_CANDIDATE_INSTALL),y)
BANANA_DUCKSTATION_LEGACY_INSTALL_TARGET = YES
define BANANA_DUCKSTATION_LEGACY_INSTALL_TARGET_CMDS
	/usr/bin/python3 -B $(BR2_EXTERNAL_BANANA_PATH)/board/duolite/stage-native-sa-candidate.py duckstation-legacy "$(TARGET_DIR)" "$(@D)/buildroot-build/bin/duckstation-nogui" "$(@D)" - "$(BR2_EXTERNAL_BANANA_PATH)/package"
endef
endif
$(eval $(cmake-package))
