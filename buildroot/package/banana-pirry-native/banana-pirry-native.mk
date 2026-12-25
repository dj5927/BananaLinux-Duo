# SPDX-License-Identifier: GPL-2.0-or-later
BANANA_PIRRY_NATIVE_VERSION = 4b7b7721ad9de6039281390762372f364a1f30a6
ifeq ($(BR2_BANANA_SM7750_SA_SOURCE_WITNESS),y)
# SM source witness must not use the whole upstream media-bearing archive.
BANANA_PIRRY_NATIVE_SOURCE = pirry-$(BANANA_PIRRY_NATIVE_VERSION)-selected-source.tar
BANANA_PIRRY_NATIVE_SELECTED_CACHE_DIR ?= $(BR2_EXTERNAL_BANANA_PATH)/package/banana-pirry-native/source-cache
BANANA_PIRRY_NATIVE_SITE = file://$(BANANA_PIRRY_NATIVE_SELECTED_CACHE_DIR)
BANANA_PIRRY_NATIVE_SITE_METHOD = file
BANANA_PIRRY_NATIVE_SELECTION_ARG = --sm-selected-source-only
else
BANANA_PIRRY_NATIVE_SITE = $(call github,pirrypirrypirry,yabasanshiro-pirry,$(BANANA_PIRRY_NATIVE_VERSION))
endif
BANANA_PIRRY_NATIVE_EXTRA_DOWNLOADS = \
	https://github.com/libigl/eigen/archive/c34a9130bc585b288703bd9716d7efae194974e2/eigen-c34a9130bc585b288703bd9716d7efae194974e2.tar.gz \
	https://github.com/nlohmann/json/archive/359f98d14065bf4e53eeb274f5987fd08f16e5bf/json-359f98d14065bf4e53eeb274f5987fd08f16e5bf.tar.gz \
	https://github.com/madler/zlib/archive/50893291621658f355bc5b4d450a8d06a563053d/zlib-50893291621658f355bc5b4d450a8d06a563053d.tar.gz
# libchdr exact positive text-only archive is separately reproduced into
# DL_DIR by rebuild-libchdr-selected.py, never downloaded as whole upstream
# archive (contains unreviewed audio test files). Source script verifies hash.
BANANA_PIRRY_NATIVE_LICENSE = GPL-2.0-or-later (source), BSD, MIT, MPL-2.0, Zlib, LGPL (mixed source review pending; supplied-binary EULA preserved, no agreement or distribution)
BANANA_PIRRY_NATIVE_LICENSE_FILES = LICENSE yabause/COPYING.txt yabause/EULA.txt yabause/src/aosdk/license.txt yabause/src/retro_arena/nanogui-sdl/LICENSE.txt yabause/src/retro_arena/rcheevos/LICENSE yabause/src/retro_arena/pugixml/pugixml_license.txt yabause/src/retro_arena/nanogui-sdl/ext/nanovg/nanovg.h yabause/src/retro_arena/nanogui-sdl/ext/nanovg/stb_truetype.h yabause/src/retro_arena/nanogui-sdl/ext/nanovg/fontstash.h yabause/src/retro_arena/nanogui-sdl/ext/eigen/COPYING.BSD yabause/src/retro_arena/nanogui-sdl/ext/eigen/COPYING.GPL yabause/src/retro_arena/nanogui-sdl/ext/eigen/COPYING.LGPL yabause/src/retro_arena/nanogui-sdl/ext/eigen/COPYING.MINPACK yabause/src/retro_arena/nanogui-sdl/ext/eigen/COPYING.MPL2 yabause/src/retro_arena/nanogui-sdl/ext/eigen/COPYING.README banana-deps/json/LICENSE.MIT banana-deps/zlib/README banana-deps/zlib/zlib.h banana-deps/libchdr/LICENSE.txt banana-deps/libchdr/deps/lzma-16.04/DOC/lzma-sdk.txt banana-deps/libchdr/deps/zlib-1.2.11/zlib.h banana-deps/libchdr/deps/crypto/md5.c banana-deps/libchdr/deps/crypto/sha1.c banana-deps/libchdr/deps/flac-1.3.2/COPYING.Xiph banana-deps/libchdr/deps/flac-1.3.2/COPYING.GPL banana-deps/libchdr/deps/flac-1.3.2/COPYING.LGPL banana-deps/libchdr/deps/flac-1.3.2/COPYING.FDL
BANANA_PIRRY_NATIVE_REDISTRIBUTE = NO
BANANA_PIRRY_NATIVE_INSTALL_TARGET = NO
BANANA_PIRRY_NATIVE_INSTALL_STAGING = NO
BANANA_PIRRY_NATIVE_EXTRACT_DEPENDENCIES = host-python3
BANANA_PIRRY_NATIVE_DEPENDENCIES = host-python3 host-cmake host-pkgconf sdl2 libegl libgles libpng zlib

define BANANA_PIRRY_NATIVE_EXTRACT_CMDS
	$(HOST_DIR)/bin/python3 -B "$(BANANA_PIRRY_NATIVE_PKGDIR)/prepare-pirry-core.py" "$(BANANA_PIRRY_NATIVE_DL_DIR)/$(BANANA_PIRRY_NATIVE_SOURCE)" "$(@D)" "$(BR2_EXTERNAL_BANANA_PATH)/.." $(BANANA_PIRRY_NATIVE_SELECTION_ARG)
	$(HOST_DIR)/bin/python3 -B "$(BANANA_PIRRY_NATIVE_PKGDIR)/prepare-pirry-deps.py" "$(@D)" "$(BANANA_PIRRY_NATIVE_DL_DIR)" "$(BR2_EXTERNAL_BANANA_PATH)/.."
endef

BANANA_PIRRY_NATIVE_CPU = $(if $(filter y,$(BR2_BANANA_SM7750_SA_SOURCE_WITNESS)),cortex-a53,cortex-a73)

define BANANA_PIRRY_NATIVE_BUILD_CMDS
	test "$(BANANA_PIRRY_COMPILE_ONLY)" = 1
	$(TARGET_MAKE_ENV) "$(HOST_DIR)/bin/cmake" -S "$(@D)/yabause" -B "$(@D)/banana-build" \
	  -DCMAKE_TOOLCHAIN_FILE="$(HOST_DIR)/share/buildroot/toolchainfile.cmake" -DCMAKE_BUILD_TYPE=Release -DCMAKE_SKIP_RPATH=ON \
	  -DCMAKE_POLICY_VERSION_MINIMUM=3.10 -DCMAKE_VERBOSE_MAKEFILE=ON \
	  -DYAB_PORTS=retro_arena -DYAB_WANT_DYNAREC_DEVMIYAX=ON -DYAB_WANT_VULKAN=OFF \
	  -DYAB_WANT_C68K=OFF -DYAB_WANT_MUSASHI=ON -DYAB_USE_SCSP2=OFF -DYAB_WANT_OPENAL=OFF \
	  -DUSE_EGL=ON -DUSE_OPENGL=OFF \
	  -DPNG_LIBRARY="$(STAGING_DIR)/usr/lib/libpng16.so" -DPNG_PNG_INCLUDE_DIR="$(STAGING_DIR)/usr/include" \
	  -DCMAKE_C_FLAGS="$(TARGET_CFLAGS) -O3 -mcpu=$(BANANA_PIRRY_NATIVE_CPU) -fno-strict-aliasing -D_GNU_SOURCE -Wno-implicit-function-declaration -Wno-incompatible-pointer-types -Wno-int-conversion" \
	  -DCMAKE_CXX_FLAGS="$(TARGET_CXXFLAGS) -O3 -mcpu=$(BANANA_PIRRY_NATIVE_CPU) -fno-strict-aliasing -D_GNU_SOURCE" \
	  -DCMAKE_EXE_LINKER_FLAGS="$(TARGET_LDFLAGS) -Wl,--allow-multiple-definition"
	$(TARGET_MAKE_ENV) "$(HOST_DIR)/bin/cmake" --build "$(@D)/banana-build" --target yabause-retro-arena -j$(PARALLEL_JOBS)
	$(HOST_DIR)/bin/python3 -B "$(BANANA_PIRRY_NATIVE_PKGDIR)/verify-build.py" "$(@D)" "$(TARGET_READELF)"
endef
$(eval $(generic-package))
