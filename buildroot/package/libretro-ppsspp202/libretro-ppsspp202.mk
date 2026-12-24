################################################################################
#
# libretro-ppsspp202
#
################################################################################

LIBRETRO_PPSSPP202_VERSION = facf1f401c5fe1cf56c66463352c80ec1f2f7419
LIBRETRO_PPSSPP202_SITE = https://github.com/hrydgard/ppsspp.git
LIBRETRO_PPSSPP202_SITE_METHOD = git
# Buildroot fetches exact gitlinks; only local target-built ARM64 code is linked.
# Source collection must be reviewed before distribution (unused Apple SDKs
# and tests must not be included in an OTA). This target does not admit a game.
LIBRETRO_PPSSPP202_GIT_SUBMODULES = YES
LIBRETRO_PPSSPP202_LICENSE = GPL-2.0+
LIBRETRO_PPSSPP202_LICENSE_FILES = LICENSE.TXT
LIBRETRO_PPSSPP202_DEPENDENCIES = retroarch libegl libgles ffmpeg libzip zstd zlib libpng freetype host-pkgconf
LIBRETRO_PPSSPP202_SUPPORTS_IN_SOURCE_BUILD = NO
LIBRETRO_PPSSPP202_CONF_OPTS = -DLIBRETRO=ON -DFORCED_CPU=aarch64 -DCMAKE_SKIP_RPATH=ON \
	-DUSING_QT_UI=OFF -DBUILD_SHARED_LIBS=OFF -DUNITTEST=OFF \
	-DSIMULATOR=OFF -DHEADLESS=OFF -DUSE_DISCORD=OFF -DUSE_MINIUPNPC=OFF \
	-DUSING_GLES2=ON -DUSING_FBDEV=ON -DUSING_EGL=OFF \
	-DVULKAN=OFF -DUSING_X11_VULKAN=OFF -DUSE_WAYLAND_WSI=OFF \
	-DUSE_VULKAN_DISPLAY_KHR=OFF -DUSE_FFMPEG=ON -DUSE_SYSTEM_FFMPEG=ON \
	-DUSE_SYSTEM_LIBZIP=ON -DUSE_SYSTEM_ZSTD=ON -DUSE_SYSTEM_LIBPNG=ON \
	-DUSE_SYSTEM_FREETYPE=ON
LIBRETRO_PPSSPP202_BUILD_OPTS = --target ppsspp_libretro
LIBRETRO_PPSSPP202_INSTALL_STAGING = NO

define LIBRETRO_PPSSPP202_INSTALL_TARGET_CMDS
	set -e; set -- $$(find $(@D)/buildroot-build -type f -name ppsspp_libretro.so); \
		test "$$#" -eq 1; \
		$(INSTALL) -D -m 0644 "$$1" $(TARGET_DIR)/usr/lib/libretro/ppsspp_libretro.so
	$(INSTALL) -D -m 0644 $(@D)/LICENSE.TXT $(TARGET_DIR)/usr/share/banana/ppsspp-2.0.2/LICENSE.TXT
	# Explicitly approved text compatibility table; the remaining asset
	# provenance and complete corresponding source are separate admission gates.
	$(INSTALL) -D -m 0644 $(@D)/assets/compat.ini $(TARGET_DIR)/usr/share/banana/ppsspp-2.0.2/compat.ini
endef

$(eval $(cmake-package))
