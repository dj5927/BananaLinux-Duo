# PC Engine and PC Engine CD-ROM.
LIBRETRO_BEETLE_PCE_FAST_VERSION = 2e08e70fdb558ad865b738d48ffab5b03c4716e7
LIBRETRO_BEETLE_PCE_FAST_SITE = $(call github,libretro,beetle-pce-fast-libretro,$(LIBRETRO_BEETLE_PCE_FAST_VERSION))
LIBRETRO_BEETLE_PCE_FAST_LICENSE = GPL-2.0
LIBRETRO_BEETLE_PCE_FAST_LICENSE_FILES = COPYING

define LIBRETRO_BEETLE_PCE_FAST_BUILD_CMDS
	$(TARGET_MAKE_ENV) $(MAKE) -C $(@D) platform=unix \
		CC="$(TARGET_CC)" CXX="$(TARGET_CXX)" AR="$(TARGET_AR)" AS="$(TARGET_AS)"
endef

define LIBRETRO_BEETLE_PCE_FAST_INSTALL_TARGET_CMDS
	$(INSTALL) -D -m 0644 $(@D)/mednafen_pce_fast_libretro.so \
		$(TARGET_DIR)/usr/lib/libretro/mednafen_pce_fast_libretro.so
endef

ifeq ($(BR2_BANANA_DUO_FAMILY),y)
define LIBRETRO_BEETLE_PCE_FAST_DUOLITE_ISO_PATCH
	$(APPLY_PATCHES) $(@D) $(BR2_EXTERNAL_BANANA_PATH)/board/duolite/pce-iso '*.patch'
endef
LIBRETRO_BEETLE_PCE_FAST_POST_PATCH_HOOKS += LIBRETRO_BEETLE_PCE_FAST_DUOLITE_ISO_PATCH

define LIBRETRO_BEETLE_PCE_FAST_DUOLITE_NOTICES
	$(INSTALL) -D -m 0644 $(@D)/COPYING \
		$(TARGET_DIR)/usr/share/licenses/duolite-portable/mednafen_pce_fast/COPYING
	$(INSTALL) -D -m 0644 $(@D)/mednafen/tremor/COPYING \
		$(TARGET_DIR)/usr/share/licenses/duolite-portable/mednafen_pce_fast/TREMOR-COPYING
	$(INSTALL) -D -m 0644 $(@D)/deps/libchdr/LICENSE.txt \
		$(TARGET_DIR)/usr/share/licenses/duolite-portable/mednafen_pce_fast/LIBCHDR-LICENSE
	$(INSTALL) -D -m 0644 $(@D)/deps/zstd/LICENSE \
		$(TARGET_DIR)/usr/share/licenses/duolite-portable/mednafen_pce_fast/ZSTD-LICENSE
	$(INSTALL) -D -m 0644 $(@D)/deps/lzma-19.00/LICENSE \
		$(TARGET_DIR)/usr/share/licenses/duolite-portable/mednafen_pce_fast/LZMA-LICENSE
	$(INSTALL) -d $(TARGET_DIR)/usr/share/banana/duolite
	printf '%s\n' 'mednafen_pce_fast:mode1-2048:v1' > $(TARGET_DIR)/usr/share/banana/duolite/pce-cd-iso
endef
LIBRETRO_BEETLE_PCE_FAST_POST_INSTALL_TARGET_HOOKS += LIBRETRO_BEETLE_PCE_FAST_DUOLITE_NOTICES
LIBRETRO_BEETLE_PCE_FAST_LICENSE_FILES += mednafen/tremor/COPYING deps/libchdr/LICENSE.txt deps/zstd/LICENSE deps/lzma-19.00/LICENSE
endif

$(eval $(generic-package))
