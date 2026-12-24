# Exact developer source compile-only qualification, never a runtime bundle.
BANANA_PEEL_NATIVE_VERSION = 0.3.1-duolite.2
BANANA_PEEL_NATIVE_SOURCE = Peel-3DS-v0.2.10-source.tar.gz
BANANA_PEEL_NATIVE_SITE = https://github.com/ievy3/Peel/releases/download/v0.2.10
BANANA_PEEL_NATIVE_EXTRA_DOWNLOADS = 	https://github.com/user-attachments/files/36810601/Peel-DuoLite-Alpha-02-02.zip 	https://raw.githubusercontent.com/Bananalinux/BananaLinux/54123092f4cb8195d01b82ad12c880d35de059d0/ui/src/kms.cpp 	https://raw.githubusercontent.com/Bananalinux/BananaLinux/54123092f4cb8195d01b82ad12c880d35de059d0/ui/src/kms.h 	https://raw.githubusercontent.com/rzrbld/bananaos_duo/3abcbcdd57b2da5f85d7cf4a56ed97a124f7d90d/overlay/ui/src/scanout.h 	https://raw.githubusercontent.com/rzrbld/bananaos_duo/3abcbcdd57b2da5f85d7cf4a56ed97a124f7d90d/overlay/ui/src/plane-selection.h 	https://raw.githubusercontent.com/rzrbld/bananaos_duo/3abcbcdd57b2da5f85d7cf4a56ed97a124f7d90d/overlay/ui/src/touch_geometry.h 	https://raw.githubusercontent.com/rzrbld/bananaos_duo/3abcbcdd57b2da5f85d7cf4a56ed97a124f7d90d/LICENSE 	https://raw.githubusercontent.com/rzrbld/bananaos_duo/3abcbcdd57b2da5f85d7cf4a56ed97a124f7d90d/patches/0001-duo-lite.patch
BANANA_PEEL_NATIVE_LICENSE = GPL-3.0-or-later (combined core; mixed vendor notice/source closure pending)
BANANA_PEEL_NATIVE_LICENSE_FILES = notices/LICENSE notices/GPL-2.0.txt 	notices/THIRD_PARTY.md notices/THIRD-PARTY-NOTICES.txt notices/Duo-Lite-display-LICENSE 	opengl/LICENSE.txt 	opengl/externals/boost/LICENSE_1_0.txt opengl/externals/cryptopp/LICENSE 	opengl/externals/dds-ktx/LICENSE opengl/externals/dllwalker/LICENSE.txt 	opengl/externals/dynarmic/LICENSE.txt opengl/externals/dynarmic/externals/robin-map/LICENSE 	opengl/externals/dynarmic/externals/biscuit/LICENSE.md 	opengl/externals/enet/LICENSE opengl/externals/faad2/faad2/COPYING 	opengl/externals/fmt/LICENSE opengl/externals/gamemode/include/gamemode_client.h 	opengl/externals/getopt/getopt.c opengl/externals/glad/include/glad/glad.h 	opengl/externals/glad/include/KHR/khrplatform.h opengl/externals/glslang/LICENSE.txt 	opengl/externals/httplib/httplib.h opengl/externals/inih/inih/LICENSE.txt 	opengl/externals/json/json.hpp opengl/externals/libressl/COPYING 	opengl/externals/libretro-common/libretro-common/include/libretro.h 	opengl/externals/lodepng/lodepng/LICENSE opengl/externals/microtar/LICENSE 	opengl/externals/nihstro/license.txt opengl/externals/oaknut/LICENSE 	opengl/externals/sirit/sirit/LICENSE.txt opengl/externals/soundtouch/COPYING.TXT 	opengl/externals/spirv-headers/LICENSE opengl/externals/spirv-tools/LICENSE 	opengl/externals/teakra/LICENSE opengl/externals/vma/LICENSE.txt 	opengl/externals/vulkan-headers/LICENSE.md opengl/externals/xxHash/LICENSE 	opengl/externals/zstd/LICENSE opengl/externals/zstd/COPYING
BANANA_PEEL_NATIVE_REDISTRIBUTE = NO
BANANA_PEEL_NATIVE_INSTALL_TARGET = NO
BANANA_PEEL_NATIVE_INSTALL_STAGING = NO
BANANA_PEEL_NATIVE_EXTRACT_DEPENDENCIES = host-python3
BANANA_PEEL_NATIVE_DEPENDENCIES = host-cmake host-ninja host-python3 host-pkgconf 	libdrm libegl libgles libgbm freetype libpng zstd alsa-lib python3 vulkan-loader

# Do NOT use generic archive extraction: the verified source input also
# has withheld assets, and the attachment additionally has a donor ELF.
define BANANA_PEEL_NATIVE_EXTRACT_CMDS
	$(HOST_DIR)/bin/python3 -B "$(BANANA_PEEL_NATIVE_PKGDIR)/prepare-package.py" 		"$(BANANA_PEEL_NATIVE_DL_DIR)" "$(@D)"
endef

define BANANA_PEEL_NATIVE_BUILD_CMDS
	test "$(BANANA_PEEL_NATIVE_COMPILE_ONLY)" = 1
	$(TARGET_MAKE_ENV) $(HOST_DIR)/bin/python3 -B "$(BANANA_PEEL_NATIVE_PKGDIR)/configure-target-core.py" 		--source "$(@D)/opengl" --build "$(@D)/opengl-build" 		--cache-lock "$(@D)/rt11-build-command.json" 		--toolchain "$(HOST_DIR)/share/buildroot/toolchainfile.cmake" 		--cmake "$(HOST_DIR)/bin/cmake" --variant opengl --jobs $(PARALLEL_JOBS)
	$(TARGET_MAKE_ENV) $(HOST_DIR)/bin/python3 -B "$(BANANA_PEEL_NATIVE_PKGDIR)/configure-target-core.py" 		--source "$(@D)/vulkan" --build "$(@D)/vulkan-build" 		--cache-lock "$(@D)/rt11-build-command.json" 		--toolchain "$(HOST_DIR)/share/buildroot/toolchainfile.cmake" 		--cmake "$(HOST_DIR)/bin/cmake" --variant vulkan --jobs $(PARALLEL_JOBS)
	$(TARGET_MAKE_ENV) TARGET_CC="$(TARGET_CC)" TARGET_CXX="$(TARGET_CXX)" 		TARGET_CFLAGS="$(TARGET_CFLAGS)" TARGET_CXXFLAGS="$(TARGET_CXXFLAGS)" 		TARGET_LDFLAGS="$(TARGET_LDFLAGS)" TARGET_SYSROOT="$(STAGING_DIR)" 		PKG_CONFIG="$(HOST_DIR)/bin/pkg-config" 		/bin/bash "$(BANANA_PEEL_NATIVE_PKGDIR)/build-frontend.sh" "$(@D)/frontend" "$(@D)/frontend/profile"
endef
$(eval $(generic-package))
