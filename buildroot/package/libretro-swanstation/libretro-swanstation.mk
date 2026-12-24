################################################################################
# SwanStation: official libretro engine, ARM64 Makefile build.
################################################################################
LIBRETRO_SWANSTATION_VERSION = 631f0fb31b809e0f889d7c551fe695788e39c1d3
LIBRETRO_SWANSTATION_SITE = $(call github,libretro,swanstation,$(LIBRETRO_SWANSTATION_VERSION))
LIBRETRO_SWANSTATION_LICENSE = GPL-3.0 (main), bundled component notices
LIBRETRO_SWANSTATION_LICENSE_FILES = LICENSE dep/libchdr/LICENSE.txt dep/libchdr/deps/lzma-25.01/LICENSE dep/libchdr/deps/miniz-3.1.1/miniz.h dep/libchdr/deps/zstd-1.5.7/zstd.h dep/openbios/LICENSE.txt dep/vixl/src/aarch64/cpu-aarch64.cc dep/vulkan-loader/src/vulkan_loader.cpp dep/xxhash/LICENSE dep/glad/include/glad.h dep/libretro-common/include/libretro.h

ifneq ($(filter y,$(BR2_BANANA_DUOLITE) $(BR2_BANANA_SM7750_BETA3_CANDIDATE)),)
LIBRETRO_SWANSTATION_BOARD_OPTS = BANANA_LITE_SOFTWARE_ONLY=1
endif

define LIBRETRO_SWANSTATION_BUILD_CMDS
	$(TARGET_MAKE_ENV) $(MAKE) -C $(@D) -f Makefile.libretro platform=unix CPU_ARCH=aarch64 CC="$(TARGET_CC)" CXX="$(TARGET_CXX)" GIT_VERSION=631f0fb GIT_HASH=631f0fb $(LIBRETRO_SWANSTATION_BOARD_OPTS)
endef

define LIBRETRO_SWANSTATION_INSTALL_TARGET_CMDS
	$(INSTALL) -D -m 0644 $(@D)/swanstation_libretro.so $(TARGET_DIR)/usr/lib/libretro/swanstation_libretro.so
	$(INSTALL) -D -m 0644 $(@D)/LICENSE $(TARGET_DIR)/usr/share/licenses/swanstation/LICENSE
	$(INSTALL) -D -m 0644 $(@D)/dep/libchdr/LICENSE.txt $(TARGET_DIR)/usr/share/licenses/swanstation/LIBCHDR-LICENSE
	$(INSTALL) -D -m 0644 $(@D)/dep/libchdr/deps/lzma-25.01/LICENSE $(TARGET_DIR)/usr/share/licenses/swanstation/LZMA-LICENSE
	$(INSTALL) -D -m 0644 $(@D)/dep/libchdr/deps/miniz-3.1.1/miniz.h $(TARGET_DIR)/usr/share/licenses/swanstation/MINIZ-NOTICE.h
	$(INSTALL) -D -m 0644 $(@D)/dep/libchdr/deps/zstd-1.5.7/zstd.h $(TARGET_DIR)/usr/share/licenses/swanstation/ZSTD-NOTICE.h
	$(INSTALL) -D -m 0644 $(@D)/dep/openbios/LICENSE.txt $(TARGET_DIR)/usr/share/licenses/swanstation/OPENBIOS-LICENSE
	$(INSTALL) -D -m 0644 $(@D)/dep/vixl/src/aarch64/cpu-aarch64.cc $(TARGET_DIR)/usr/share/licenses/swanstation/VIXL-NOTICE.cc
	$(INSTALL) -D -m 0644 $(@D)/dep/vulkan-loader/src/vulkan_loader.cpp $(TARGET_DIR)/usr/share/licenses/swanstation/VULKAN-LOADER-NOTICE.cpp
	$(INSTALL) -D -m 0644 $(@D)/dep/xxhash/LICENSE $(TARGET_DIR)/usr/share/licenses/swanstation/XXHASH-LICENSE
endef

$(eval $(generic-package))
