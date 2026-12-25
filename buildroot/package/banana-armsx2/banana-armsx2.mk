BANANA_ARMSX2_VERSION = 28dba6071d25398032d830eda9ce3f675ac0e645
# Named source witness must create this exact filtered archive before make source.
# No fall back to the full upstream checkout, which contains unrelated media.
BANANA_ARMSX2_SOURCE = armsx2-$(BANANA_ARMSX2_VERSION)-selected-source.tar
BANANA_ARMSX2_SOURCE_CACHE_DIR ?= $(BR2_EXTERNAL_BANANA_PATH)/package/banana-armsx2/source-cache
BANANA_ARMSX2_SITE = file://$(BANANA_ARMSX2_SOURCE_CACHE_DIR)
BANANA_ARMSX2_SITE_METHOD = file
BANANA_ARMSX2_LICENSE = GPL-3.0+ (emulator), mixed bundled licenses (see individual notices)
BANANA_ARMSX2_LICENSE_FILES = COPYING.GPLv3 \
	bin/docs/ThirdPartyLicenses.html \
	3rdparty/cpuinfo/LICENSE \
	3rdparty/cpuinfo/deps/clog/LICENSE \
	3rdparty/cubeb/LICENSE \
	3rdparty/d3d12memalloc/LICENSE.txt \
	3rdparty/d3d12memalloc/NOTICES.txt \
	3rdparty/discord-rpc/LICENSE \
	3rdparty/fast_float/LICENSE-APACHE \
	3rdparty/fast_float/LICENSE-BOOST \
	3rdparty/fast_float/LICENSE-MIT \
	3rdparty/fmt/LICENSE \
	3rdparty/googletest/LICENSE \
	3rdparty/imgui/LICENSE.txt \
	3rdparty/libchdr/LICENSE.txt \
	3rdparty/libzip/LICENSE \
	3rdparty/lzma/LICENSE.txt \
	3rdparty/plutosvg/LICENSE \
	3rdparty/plutovg/LICENSE \
	3rdparty/promptfont/LICENSE.txt \
	3rdparty/rainterface/LICENSE \
	3rdparty/rapidjson/license.txt \
	3rdparty/rcheevos/LICENSE \
	3rdparty/simpleini/LICENCE.txt \
	3rdparty/soundtouch/COPYING.TXT \
	3rdparty/vixl/LICENCE \
	3rdparty/vulkan/LICENSE.md \
	3rdparty/vulkan/include/LICENSE.txt \
	3rdparty/winwil/LICENSE \
	3rdparty/xbyak/xbyak/COPYRIGHT \
	3rdparty/zydis/LICENSE \
	3rdparty/zydis/dependencies/zycore/LICENSE \
	pcsx2/Docs/License.txt \
	platforms/android/app/src/main/cpp/3rdparty/dxbc/LICENSE.md
BANANA_ARMSX2_DEPENDENCIES = banana-sdl3 banana-armsx2-shaderc jpeg libpng zlib zstd lz4 webp freetype libcurl libpcap fontconfig dbus libudev-zero vulkan-headers vulkan-loader libegl libgles host-pkgconf
BANANA_ARMSX2_SUPPORTS_IN_SOURCE_BUILD = NO
BANANA_ARMSX2_CONF_OPTS = -DCMAKE_SKIP_RPATH=ON -DBUILD_SHARED_LIBS=OFF -DENABLE_TESTS=OFF \
	-DENABLE_RECOMPILER_TEST_HOOKS=OFF -DENABLE_QT_UI=OFF -DENABLE_QT_DEBUGGER=OFF \
	-DENABLE_SDL_FRONTEND=ON -DENABLE_LIBRETRO=OFF -DENABLE_GSRUNNER=OFF \
	-DENABLE_VURUNNER=OFF -DENABLE_EERUNNER=OFF -DLTO_PCSX2_CORE=OFF \
	-DUSE_OPENGL=ON -DUSE_GLES=ON -DUSE_VULKAN=ON -DARMSX2_ENABLE_LSFG=ON -DX11_API=OFF -DWAYLAND_API=OFF \
	-DUSE_BACKTRACE=OFF -DENABLE_SETCAP=OFF -DBUNDLE_EMOJI_FONT=OFF \
	-DENABLE_MOBILE_GAMEDB_OVERLAY=OFF -DARMSX2_EMBED_RESOURCES=OFF -DARMSX2_EMBED_PATCHES=OFF \
	-DPLUTOVG_BUILD_EXAMPLES=OFF -DPLUTOSVG_BUILD_EXAMPLES=OFF -DPLUTOSVG_ENABLE_FREETYPE=ON \
	-DSHADERC_LIBRARY=$(STAGING_DIR)/usr/lib/libshaderc_combined.a \
	-DSHADERC_INCLUDE_DIR=$(STAGING_DIR)/usr/include \
	-DARMSX2_VERSION=source-28dba6071d25398032d830eda9ce3f675ac0e645
# The upstream ARM64 JIT requires Clang preserve_most (vtlb.h); never
# substitute GCC or weaken that calling convention. This package alone uses
# private compiler wrappers with the exact Buildroot Bootlin target SDK.
BANANA_ARMSX2_CONF_OPTS += -DCMAKE_C_COMPILER=$(BANANA_ARMSX2_DIR)/banana-clang17/cc \
	-DCMAKE_CXX_COMPILER=$(BANANA_ARMSX2_DIR)/banana-clang17/cxx \
	-DCMAKE_AR=/usr/bin/llvm-ar-17 -DCMAKE_RANLIB=/usr/bin/llvm-ranlib-17 -DCMAKE_NM=/usr/bin/llvm-nm-17 \
	-DCMAKE_C_FLAGS="$(TARGET_CFLAGS) -march=armv8-a -moutline-atomics $(if $(filter y,$(BR2_BANANA_SM7750_SA_SOURCE_WITNESS)),-mtune=cortex-a53)" \
	-DCMAKE_CXX_FLAGS="$(TARGET_CXXFLAGS) -march=armv8-a -moutline-atomics $(if $(filter y,$(BR2_BANANA_SM7750_SA_SOURCE_WITNESS)),-mtune=cortex-a53)" \
	-DCMAKE_EXE_LINKER_FLAGS="$(TARGET_LDFLAGS) --ld-path=/usr/bin/ld.lld-17 --rtlib=libgcc --unwindlib=libgcc" \
	-DCMAKE_SHARED_LINKER_FLAGS="$(TARGET_LDFLAGS) --ld-path=/usr/bin/ld.lld-17 --rtlib=libgcc --unwindlib=libgcc" \
	-DCMAKE_MODULE_LINKER_FLAGS="$(TARGET_LDFLAGS) --ld-path=/usr/bin/ld.lld-17 --rtlib=libgcc --unwindlib=libgcc"
define BANANA_ARMSX2_VERIFY_PRIVATE_CLANG17
	/usr/bin/python3 -B $(BR2_EXTERNAL_BANANA_PATH)/package/banana-armsx2/verify-clang17-host.py prepare "$(HOST_DIR)" "$(STAGING_DIR)" "$(GNU_TARGET_NAME)" "$(TARGET_CROSS)" "$(@D)"
endef
BANANA_ARMSX2_PRE_CONFIGURE_HOOKS += BANANA_ARMSX2_VERIFY_PRIVATE_CLANG17
BANANA_ARMSX2_BUILD_OPTS = --target pcsx2-sdl
BANANA_ARMSX2_INSTALL_STAGING = NO
BANANA_ARMSX2_INSTALL_TARGET = NO
ifeq ($(BR2_BANANA_DUOLITE_GPU_SA_DEV_INSTALL),y)
BANANA_ARMSX2_INSTALL_TARGET = YES
define BANANA_ARMSX2_INSTALL_TARGET_CMDS
	/usr/bin/python3 -B $(BR2_EXTERNAL_BANANA_PATH)/board/duolite/gpu-sa-development/install.py engine armsx2 "$(@D)" "$(TARGET_DIR)" $(BANANA_ARMSX2_LICENSE_FILES)
endef
endif
$(eval $(cmake-package))
