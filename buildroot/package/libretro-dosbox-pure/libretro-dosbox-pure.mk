################################################################################
#
# libretro-dosbox-pure: DOSBox Pure, the MS-DOS core RG DS Play loads for .zip, .dosz and disc images in a dos folder
#
################################################################################

# 1.0-preview8 (libretro's mirror; upstream moved to codeberg.org/schelling/dosbox-pure)
LIBRETRO_DOSBOX_PURE_VERSION = e39497e7c2a32c67c26e6598dd14f6d58c384bfd
LIBRETRO_DOSBOX_PURE_SITE = $(call github,libretro,dosbox-pure,$(LIBRETRO_DOSBOX_PURE_VERSION))
LIBRETRO_DOSBOX_PURE_LICENSE = GPL-2.0+
LIBRETRO_DOSBOX_PURE_LICENSE_FILES = LICENSE

# Recompiler page size is 4 KiB on both boards. Do not inherit host architecture or RG DS ARMv8.2 on Duo Lite.
LIBRETRO_DOSBOX_PURE_CPU_FLAGS = -mcpu=cortex-a55
ifeq ($(BR2_BANANA_DUOLITE),y)
LIBRETRO_DOSBOX_PURE_CPU_FLAGS = $(TARGET_CXXFLAGS) -mcpu=cortex-a73
endif
define LIBRETRO_DOSBOX_PURE_BUILD_CMDS
	$(TARGET_MAKE_ENV) $(MAKE) -C $(@D) platform=unix CXX="$(TARGET_CXX)" STRIP="$(TARGET_STRIP)" \
		MAKE_CPUFLAGS="-DPAGESIZE=4096 $(LIBRETRO_DOSBOX_PURE_CPU_FLAGS)"
endef

define LIBRETRO_DOSBOX_PURE_INSTALL_TARGET_CMDS
	$(INSTALL) -D -m 0644 $(@D)/dosbox_pure_libretro.so $(TARGET_DIR)/usr/lib/libretro/dosbox_pure_libretro.so
endef

$(eval $(generic-package))
