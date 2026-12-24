BANANA_GBADS_VERSION = 2b7130a3b9499c699ca67a2714766ed409339a89
BANANA_GBADS_SITE = $(call github,kyannon,gba-ds,$(BANANA_GBADS_VERSION))
BANANA_GBADS_LICENSE = GPL-3.0
BANANA_GBADS_LICENSE_FILES = LICENSE
BANANA_GBADS_DEPENDENCIES = banana-gbads-mgba sdl2
BANANA_GBADS_INSTALL_STAGING = NO
BANANA_GBADS_INSTALL_TARGET = NO
define BANANA_GBADS_COPY_LOWER_OWNER
	$(INSTALL) -m 0644 $(BR2_EXTERNAL_BANANA_PATH)/board/duolite/gbads-native-save-tx.h $(@D)/src/gbads-native-save-tx.h
	$(INSTALL) -m 0644 $(BR2_EXTERNAL_BANANA_PATH)/board/duolite/gbads-native-transaction-vfile.h $(@D)/src/gbads-native-transaction-vfile.h
	$(INSTALL) -m 0644 $(BR2_EXTERNAL_BANANA_PATH)/board/duolite/gbads-lower-transport.h $(@D)/src/gbads-lower-transport.h
	$(INSTALL) -m 0644 $(BR2_EXTERNAL_BANANA_PATH)/board/duolite/gbads-lower-client.h $(@D)/src/gbads-lower-client.h
endef
BANANA_GBADS_POST_PATCH_HOOKS += BANANA_GBADS_COPY_LOWER_OWNER
define BANANA_GBADS_BUILD_CMDS
	$(TARGET_MAKE_ENV) $(MAKE) -C $(@D) \
		CC="$(TARGET_CC)" \
		MGBA_SRC="$(BANANA_GBADS_MGBA_DIR)" \
		MGBA_BUILD="$(BANANA_GBADS_MGBA_DIR)/buildroot-build" \
		SDL_PREFIX="$(STAGING_DIR)/usr" \
		OUT="$(@D)/build/banana-lite" \
		OPTFLAGS="$(TARGET_CFLAGS) -D_GNU_SOURCE -DGBADS_BANANA_DUOLITE_COMPILE_ONLY=1" \
		LDFLAGS="$(TARGET_LDFLAGS) -Wl,--no-gc-sections,--no-as-needed -L$(STAGING_DIR)/usr/lib -Wl,-rpath-link,$(STAGING_DIR)/usr/lib" \
		"$(@D)/build/banana-lite/gba-ds"
endef
$(eval $(generic-package))
