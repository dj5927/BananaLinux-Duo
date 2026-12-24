# Neo Geo Pocket and Neo Geo Pocket Color.
LIBRETRO_BEETLE_NGP_VERSION = a50d5ac288a81f2104ddf43195a4efdd15c72227
LIBRETRO_BEETLE_NGP_SITE = $(call github,libretro,beetle-ngp-libretro,$(LIBRETRO_BEETLE_NGP_VERSION))
LIBRETRO_BEETLE_NGP_LICENSE = GPL-2.0
LIBRETRO_BEETLE_NGP_LICENSE_FILES = COPYING

define LIBRETRO_BEETLE_NGP_BUILD_CMDS
	$(TARGET_MAKE_ENV) $(MAKE) -C $(@D) platform=unix \
		CC="$(TARGET_CC)" CXX="$(TARGET_CXX)" AR="$(TARGET_AR)" AS="$(TARGET_AS)"
endef

define LIBRETRO_BEETLE_NGP_INSTALL_TARGET_CMDS
	$(INSTALL) -D -m 0644 $(@D)/mednafen_ngp_libretro.so \
		$(TARGET_DIR)/usr/lib/libretro/mednafen_ngp_libretro.so
endef

# The same exact pinned COPYING accompanies both Duo family core builds.
ifeq ($(BR2_BANANA_DUO_FAMILY),y)
define LIBRETRO_BEETLE_NGP_DUOLITE_NOTICES
	$(INSTALL) -D -m 0644 $(@D)/COPYING \
		$(TARGET_DIR)/usr/share/licenses/duolite-portable/mednafen_ngp/COPYING
endef
LIBRETRO_BEETLE_NGP_POST_INSTALL_TARGET_HOOKS += LIBRETRO_BEETLE_NGP_DUOLITE_NOTICES
endif

$(eval $(generic-package))
