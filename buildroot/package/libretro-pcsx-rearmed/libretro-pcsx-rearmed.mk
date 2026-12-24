################################################################################
#
# libretro-pcsx-rearmed
#
################################################################################

LIBRETRO_PCSX_REARMED_VERSION = 739260736b4d6ab22921ffd2391762476199c434
LIBRETRO_PCSX_REARMED_SITE = https://github.com/libretro/pcsx_rearmed.git
LIBRETRO_PCSX_REARMED_SITE_METHOD = git
LIBRETRO_PCSX_REARMED_GIT_SUBMODULES = YES
LIBRETRO_PCSX_REARMED_LICENSE = GPL-2.0
LIBRETRO_PCSX_REARMED_LICENSE_FILES = COPYING

# The aarch64 build (Banana's only target): the ari64 dynarec, the NEON software rasterizer (the fast GPU path on the
# Cortex-A55; RetroArch gives it the GLES/KMSDRM output), and no physical CD-ROM probing (neither handheld has an
# optical drive). ARCH/DYNAREC/BUILTIN_GPU are auto-detected for aarch64; pinned here so a Makefile change can't
# silently switch them.
define LIBRETRO_PCSX_REARMED_BUILD_CMDS
	$(TARGET_MAKE_ENV) $(MAKE) -C $(@D) -f Makefile.libretro platform=unix \
		CC="$(TARGET_CC)" CXX="$(TARGET_CXX)" \
		ARCH=arm64 DYNAREC=ari64 BUILTIN_GPU=neon HAVE_PHYSICAL_CDROM=0
endef

define LIBRETRO_PCSX_REARMED_INSTALL_TARGET_CMDS
	$(INSTALL) -D -m 0644 $(@D)/pcsx_rearmed_libretro.so $(TARGET_DIR)/usr/lib/libretro/pcsx_rearmed_libretro.so
endef

ifeq ($(BR2_BANANA_DUO_FAMILY),y)
define LIBRETRO_PCSX_REARMED_DUOLITE_NOTICES
	$(INSTALL) -D -m 0644 $(@D)/COPYING \
		$(TARGET_DIR)/usr/share/licenses/duolite-portable/pcsx_rearmed/COPYING
	$(INSTALL) -D -m 0644 $(@D)/deps/libchdr/LICENSE.txt \
		$(TARGET_DIR)/usr/share/licenses/duolite-portable/pcsx_rearmed/LIBCHDR-LICENSE
	$(INSTALL) -D -m 0644 $(@D)/deps/libchdr/deps/lzma-26.02/LICENSE \
		$(TARGET_DIR)/usr/share/licenses/duolite-portable/pcsx_rearmed/LZMA-LICENSE
	$(INSTALL) -D -m 0644 $(@D)/deps/libchdr/deps/zstd-1.5.7/zstd.h \
		$(TARGET_DIR)/usr/share/licenses/duolite-portable/pcsx_rearmed/ZSTD-ATTRIBUTION.h
	$(INSTALL) -D -m 0644 $(@D)/deps/libchdr/deps/miniz-3.1.2/miniz.h \
		$(TARGET_DIR)/usr/share/licenses/duolite-portable/pcsx_rearmed/MINIZ-LICENSE.h
endef
LIBRETRO_PCSX_REARMED_POST_INSTALL_TARGET_HOOKS += LIBRETRO_PCSX_REARMED_DUOLITE_NOTICES
LIBRETRO_PCSX_REARMED_LICENSE_FILES += deps/libchdr/LICENSE.txt deps/libchdr/deps/lzma-26.02/LICENSE deps/libchdr/deps/zstd-1.5.7/zstd.h deps/libchdr/deps/miniz-3.1.2/miniz.h
endif

$(eval $(generic-package))
