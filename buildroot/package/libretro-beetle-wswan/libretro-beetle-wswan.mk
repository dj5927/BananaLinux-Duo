# WonderSwan and WonderSwan Color.
LIBRETRO_BEETLE_WSWAN_VERSION = 4b01295838ea89e3f1355bbe4cb5cf98aa6108cd
LIBRETRO_BEETLE_WSWAN_SITE = $(call github,libretro,beetle-wswan-libretro,$(LIBRETRO_BEETLE_WSWAN_VERSION))
LIBRETRO_BEETLE_WSWAN_LICENSE = GPL-2.0
LIBRETRO_BEETLE_WSWAN_LICENSE_FILES = COPYING

define LIBRETRO_BEETLE_WSWAN_BUILD_CMDS
	$(TARGET_MAKE_ENV) $(MAKE) -C $(@D) platform=unix \
		CC="$(TARGET_CC)" CXX="$(TARGET_CXX)" AR="$(TARGET_AR)" AS="$(TARGET_AS)"
endef

define LIBRETRO_BEETLE_WSWAN_INSTALL_TARGET_CMDS
	$(INSTALL) -D -m 0644 $(@D)/mednafen_wswan_libretro.so \
		$(TARGET_DIR)/usr/lib/libretro/mednafen_wswan_libretro.so
endef

# The same exact pinned COPYING accompanies both Duo family core builds.
ifeq ($(BR2_BANANA_DUO_FAMILY),y)
define LIBRETRO_BEETLE_WSWAN_DUOLITE_NOTICES
	$(INSTALL) -D -m 0644 $(@D)/COPYING \
		$(TARGET_DIR)/usr/share/licenses/duolite-portable/mednafen_wswan/COPYING
endef
LIBRETRO_BEETLE_WSWAN_POST_INSTALL_TARGET_HOOKS += LIBRETRO_BEETLE_WSWAN_DUOLITE_NOTICES
endif

$(eval $(generic-package))
