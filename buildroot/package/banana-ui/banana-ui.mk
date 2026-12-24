################################################################################
#
# banana-ui
#
################################################################################

BANANA_UI_VERSION = local
BANANA_UI_SITE = $(BR2_EXTERNAL_BANANA_PATH)/../ui
BANANA_UI_SITE_METHOD = local
BANANA_UI_LICENSE = MIT
BANANA_UI_LICENSE_FILES = LICENSE
BANANA_UI_DEPENDENCIES = freetype libdrm alsa-lib zlib host-pkgconf libcurl openssl libssh2 libsmb2 libpng

ifeq ($(BR2_BANANA_DUO_FAMILY)$(BR2_PACKAGE_BANANAFRONT),yy)
# Same current pinned package/menu source across all Duo profiles.
BANANA_UI_DEPENDENCIES += bananafront
BANANA_UI_DUO_MENU = DUO_GAME_MENU_SRC="$(BANANAFRONT_DIR)/src"
BANANA_UI_LICENSE := $(BANANA_UI_LICENSE), GPL-3.0+ (BananaFront pause menu)
ifeq ($(BR2_BANANA_DUOLITE),y)
BANANA_UI_DUO_MENU += DUO_FBNEO_OWNER_SRC="$(BR2_EXTERNAL_BANANA_PATH)/board/duolite"
endif
endif

# Common SM source remains nonbootable config-only. Actual owner-test UI
# compile requires the distinct merged adapter and reviewed future source lock.
ifeq ($(BR2_BANANA_SM7750_BETA3_CANDIDATE),y)
BANANA_UI_SM7750_BUILD = SM7750_OWNER_TEST=1
else ifeq ($(BR2_BANANA_SM7750_BF_QUALIFICATION),y)
BANANA_UI_SM7750_BUILD = SM7750_BF_QUALIFICATION=1
endif

define BANANA_UI_BUILD_CMDS
	# (CC too: banana-ui links rcheevos' rhash, C built with CC - the host's cc otherwise)
	$(TARGET_MAKE_ENV) $(MAKE) -B -C $(@D) CXX="$(TARGET_CXX)" CC="$(TARGET_CC)" CFLAGS="$(TARGET_CFLAGS)" PKG_CONFIG="$(PKG_CONFIG_HOST_BINARY)" \
		CXXFLAGS="$(TARGET_CXXFLAGS) -O2" LDFLAGS="$(TARGET_LDFLAGS)" $(BANANA_UI_DUO_MENU) $(BANANA_UI_SM7750_BUILD) banana-ui banana-scrape banana-sync banana-bshare banana-fetch perfect-overlay-fit
	$(TARGET_MAKE_ENV) $(MAKE) -B -C $(@D) CC="$(TARGET_CC)" PKG_CONFIG="$(PKG_CONFIG_HOST_BINARY)" CFLAGS="$(TARGET_CFLAGS)" \
		LDFLAGS="$(TARGET_LDFLAGS)" banana-leaseshim.so libasound_module_pcm_banana_eq.so libbanana-port-audio.so
	# Activity (store/apps/activity, #213): built here from its source, not the prebuilt binary beside it
	$(TARGET_CXX) $(TARGET_CXXFLAGS) -O2 -std=c++17 $(TARGET_LDFLAGS) -o $(@D)/banana-activity \
		-I$(STAGING_DIR)/usr/include/freetype2 $(BR2_EXTERNAL_BANANA_PATH)/../store/apps/activity/banana-activity.cpp -lfreetype
	$(TARGET_CXX) $(TARGET_CXXFLAGS) -O2 -std=c++17 $(TARGET_LDFLAGS) -o $(@D)/banana-randomizer \
		$(BR2_EXTERNAL_BANANA_PATH)/../store/apps/randomizer/banana-randomizer.cpp
endef

define BANANA_UI_INSTALL_TARGET_CMDS
	$(TARGET_MAKE_ENV) $(MAKE) -C $(@D) DESTDIR=$(TARGET_DIR) install
	$(INSTALL) -D -m 0755 $(@D)/banana-activity $(TARGET_DIR)/usr/bin/banana-activity
	mkdir -p $(TARGET_DIR)/usr/share/banana/apps/activity
	touch $(TARGET_DIR)/usr/share/banana/apps/activity/Activity.app
	$(INSTALL) -D -m 0755 $(@D)/banana-randomizer $(TARGET_DIR)/usr/bin/banana-randomizer
	mkdir -p $(TARGET_DIR)/usr/share/banana/apps/randomizer
	touch $(TARGET_DIR)/usr/share/banana/apps/randomizer/Randomizer.app
endef

$(eval $(generic-package))
