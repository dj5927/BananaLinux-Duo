################################################################################
#
# banana-ppsspp-sa202
#
################################################################################

BANANA_PPSSPP_SA202_VERSION = facf1f401c5fe1cf56c66463352c80ec1f2f7419
BANANA_PPSSPP_SA202_SITE = https://github.com/hrydgard/ppsspp.git
BANANA_PPSSPP_SA202_SITE_METHOD = git
# Same exact official recursive git4 archive already source-qualified.
# DL_SUBDIR controls Buildroot's tar member prefix. Its historical name is
# source transport only: no RetroArch dependency, compilation, or install.
BANANA_PPSSPP_SA202_DL_SUBDIR = libretro-ppsspp202
BANANA_PPSSPP_SA202_SOURCE = libretro-ppsspp202-$(BANANA_PPSSPP_SA202_VERSION)-git4.tar.gz
# Buildroot fetches exact gitlinks; only local target-built ARM64 code is linked.
# Source collection must be reviewed before distribution (unused Apple SDKs
# and tests must not be included in an OTA). This target does not admit a game.
BANANA_PPSSPP_SA202_GIT_SUBMODULES = YES
BANANA_PPSSPP_SA202_LICENSE = GPL-2.0+
BANANA_PPSSPP_SA202_LICENSE_FILES = LICENSE.TXT
BANANA_PPSSPP_SA202_DEPENDENCIES = banana-sdl3 banana-sdl3-ttf libegl libgles ffmpeg libzip zstd zlib libpng freetype host-pkgconf
BANANA_PPSSPP_SA202_SUPPORTS_IN_SOURCE_BUILD = NO
BANANA_PPSSPP_SA202_CONF_OPTS = -DLIBRETRO=OFF -DFORCED_CPU=aarch64 -DCMAKE_SKIP_RPATH=ON \
	-DUSING_QT_UI=OFF -DBUILD_SHARED_LIBS=OFF -DUNITTEST=OFF \
	-DSIMULATOR=OFF -DHEADLESS=OFF -DUSE_DISCORD=OFF -DUSE_MINIUPNPC=OFF \
	-DUSING_GLES2=ON -DUSING_FBDEV=ON -DUSING_EGL=OFF \
	-DPPSSPP_NO_X11=ON -DCMAKE_DISABLE_FIND_PACKAGE_X11=TRUE \
	-DUSING_X11_VULKAN=OFF -DUSE_WAYLAND_WSI=OFF \
	-DUSE_VULKAN_DISPLAY_KHR=OFF -DUSE_FFMPEG=ON -DUSE_SYSTEM_FFMPEG=ON \
	-DUSE_SYSTEM_LIBZIP=ON -DUSE_SYSTEM_ZSTD=ON -DUSE_SYSTEM_LIBPNG=ON \
	-DUSE_SYSTEM_FREETYPE=ON
# Separate opt-in source witness; existing GLES lane remains unchanged.
# Upstream Unix CMake can shadow VULKAN's cache value: actual native Vulkan
# objects and SDL feature macros must be checked before any compile admission.
ifeq ($(BR2_PACKAGE_BANANA_PPSSPP_SA202_VULKAN),y)
BANANA_PPSSPP_SA202_DEPENDENCIES += vulkan-headers vulkan-loader
BANANA_PPSSPP_SA202_CONF_OPTS += -DVULKAN=ON -DCMAKE_DISABLE_FIND_PACKAGE_Wayland=TRUE -DCMAKE_EXPORT_COMPILE_COMMANDS=ON
else
BANANA_PPSSPP_SA202_CONF_OPTS += -DVULKAN=OFF
endif
BANANA_PPSSPP_SA202_BUILD_OPTS = --target PPSSPPSDL
BANANA_PPSSPP_SA202_INSTALL_STAGING = NO
BANANA_PPSSPP_SA202_INSTALL_TARGET = NO
ifeq ($(BR2_BANANA_DUOLITE_GPU_SA_DEV_INSTALL),y)
BANANA_PPSSPP_SA202_CONF_OPTS += -DBANANA_DUOLITE_GPU_DEV_INSTALL=ON
BANANA_PPSSPP_SA202_INSTALL_TARGET = YES
define BANANA_PPSSPP_SA202_INSTALL_TARGET_CMDS
	/usr/bin/python3 -B $(BR2_EXTERNAL_BANANA_PATH)/board/duolite/gpu-sa-development/install.py engine ppsspp-sa202 "$(@D)" "$(TARGET_DIR)" $(BANANA_PPSSPP_SA202_LICENSE_FILES)
	/usr/bin/python3 -B $(BR2_EXTERNAL_BANANA_PATH)/board/duolite/gpu-sa-development/install.py extra-notices ppsspp-sa202 "$(@D)" "$(TARGET_DIR)" "$(BR2_EXTERNAL_BANANA_PATH)/board/duolite/gpu-sa-development/ppsspp-notices.json"
endef
endif


$(eval $(cmake-package))
