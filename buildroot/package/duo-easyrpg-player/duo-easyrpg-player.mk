DUO_EASYRPG_PLAYER_VERSION = 409a0bff37f0049f93286ee2019d851301eb7506
DUO_EASYRPG_PLAYER_SITE = $(call github,EasyRPG,Player,$(DUO_EASYRPG_PLAYER_VERSION))
DUO_EASYRPG_PLAYER_LICENSE = GPL-3.0+
DUO_EASYRPG_PLAYER_LICENSE_FILES = COPYING
DUO_EASYRPG_PLAYER_SUPPORTS_IN_SOURCE_BUILD = NO
DUO_EASYRPG_PLAYER_DEPENDENCIES = host-pkgconf alsa-lib duo-easyrpg-liblcf \
	sdl2 fluidsynth fmt freetype harfbuzz libpng libvorbis mpg123 pixman zlib
DUO_EASYRPG_PLAYER_CPU_TUNE = $(if $(filter y,$(BR2_BANANA_SM7750_SA_SOURCE_WITNESS)),cortex-a53,cortex-a73)
DUO_EASYRPG_PLAYER_CONF_OPTS = \
	-DCMAKE_NO_SYSTEM_FROM_IMPORTED=ON -DCMAKE_SKIP_RPATH=ON \
	-DCMAKE_FIND_PACKAGE_PREFER_CONFIG=ON -DPLAYER_BUILD_LIBLCF=OFF \
	-DSDL2_DIR=$(STAGING_DIR)/usr/lib/cmake/SDL2 \
	-DPLAYER_TARGET_PLATFORM=SDL2 -DPLAYER_ENABLE_TESTS=OFF \
	-DPLAYER_WITH_FREETYPE=ON -DPLAYER_WITH_HARFBUZZ=ON \
	-DPLAYER_WITH_FLUIDSYNTH=ON -DPLAYER_WITH_LHASA=OFF \
	-DCMAKE_CXX_FLAGS="$(TARGET_CXXFLAGS) -march=armv8-a -mtune=$(DUO_EASYRPG_PLAYER_CPU_TUNE)"

define DUO_EASYRPG_PLAYER_APPLY_COMMON_PATCHES
	$(APPLY_PATCHES) $(@D) $(BR2_EXTERNAL_BANANA_PATH)/patches/easyrpg-player '*.patch'
endef
DUO_EASYRPG_PLAYER_POST_PATCH_HOOKS += DUO_EASYRPG_PLAYER_APPLY_COMMON_PATCHES

define DUO_EASYRPG_PLAYER_APPLY_LITE_OWNER
	$(APPLY_PATCHES) $(@D) $(BR2_EXTERNAL_BANANA_PATH)/pending-patches/duo-easyrpg-player '*.patch'
	$(INSTALL) -m0644 $(BR2_EXTERNAL_BANANA_PATH)/duolite-game-hud.h $(@D)/src/platform/sdl/duolite-game-hud.h
endef
ifeq ($(BR2_BANANA_DUOLITE),y)
DUO_EASYRPG_PLAYER_POST_PATCH_HOOKS += DUO_EASYRPG_PLAYER_APPLY_LITE_OWNER
endif
ifeq ($(BR2_BANANA_SM7750_SA_SOURCE_WITNESS),y)
# No Lite lease shim, pilot marker, launcher or executable install on SM.
DUO_EASYRPG_PLAYER_INSTALL_TARGET = NO
endif

define DUO_EASYRPG_PLAYER_CHECK_LITE_SDL
	test "$$(sed -n 's/^SDL2_DIR:[^=]*=//p' $(DUO_EASYRPG_PLAYER_BUILDDIR)/CMakeCache.txt)" = \
		"$(STAGING_DIR)/usr/lib/cmake/SDL2"
endef
DUO_EASYRPG_PLAYER_POST_CONFIGURE_HOOKS += DUO_EASYRPG_PLAYER_CHECK_LITE_SDL
define DUO_EASYRPG_PLAYER_INSTALL_TARGET_CMDS
	$(TARGET_READELF) -d $(DUO_EASYRPG_PLAYER_BUILDDIR)/easyrpg-player | \
		grep -F 'Shared library: [libSDL2-2.0.so.0]'
	$(INSTALL) -D -m 0755 $(DUO_EASYRPG_PLAYER_PKGDIR)/run-rpg-duolite \
		$(TARGET_DIR)/usr/libexec/banana/run-rpg-duolite
	$(INSTALL) -D -m 0644 $(DUO_EASYRPG_PLAYER_PKGDIR)/gamecontrollerdb-duolite-xbox.txt \
		$(TARGET_DIR)/usr/share/banana/portmaster/gamecontrollerdb-duolite-xbox.txt
	$(INSTALL) -D -m 0755 $(DUO_EASYRPG_PLAYER_BUILDDIR)/easyrpg-player \
		$(TARGET_DIR)/usr/lib/banana/duolite-easyrpg/easyrpg/easyrpg-player
	$(INSTALL) -D -m 0644 $(@D)/COPYING \
		$(TARGET_DIR)/usr/share/licenses/duolite-easyrpg/PLAYER-COPYING
	$(INSTALL) -D -m 0644 $(DUO_EASYRPG_LIBLCF_SRCDIR)/COPYING \
		$(TARGET_DIR)/usr/share/licenses/duolite-easyrpg/LIBLCF-COPYING
	$(INSTALL) -d $(TARGET_DIR)/usr/share/banana/duolite
	printf '%s\n' 'duolite-easyrpg-stock-sdl-v1' > $(TARGET_DIR)/usr/share/banana/duolite/easyrpg-pilot
endef
$(eval $(cmake-package))
