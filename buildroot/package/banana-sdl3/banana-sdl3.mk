BANANA_SDL3_VERSION = 3.4.10
BANANA_SDL3_SOURCE = SDL3-$(BANANA_SDL3_VERSION).tar.gz
BANANA_SDL3_SITE = https://www.libsdl.org/release
BANANA_SDL3_LICENSE = Zlib
BANANA_SDL3_LICENSE_FILES = LICENSE.txt
BANANA_SDL3_DEPENDENCIES = alsa-lib libdrm libgbm libegl libgles libudev-zero host-pkgconf
BANANA_SDL3_INSTALL_STAGING = YES
BANANA_SDL3_INSTALL_TARGET = NO
ifeq ($(BR2_BANANA_DUOLITE_GPU_SA_DEV_INSTALL),y)
BANANA_SDL3_INSTALL_TARGET = YES
define BANANA_SDL3_INSTALL_TARGET_CMDS
	/usr/bin/python3 -B $(BR2_EXTERNAL_BANANA_PATH)/board/duolite/gpu-sa-development/install.py shared libSDL3.so.0 "$(STAGING_DIR)" "$(@D)" "$(TARGET_DIR)"
endef
endif
BANANA_SDL3_SUPPORTS_IN_SOURCE_BUILD = NO
BANANA_SDL3_CONF_OPTS = -DSDL_SHARED=ON -DSDL_STATIC=OFF \
	-DSDL_TEST_LIBRARY=OFF -DSDL_TESTS=OFF -DSDL_EXAMPLES=OFF \
	-DSDL_INSTALL=ON -DSDL_INSTALL_CPACK=OFF \
	-DSDL_KMSDRM=ON -DSDL_KMSDRM_SHARED=OFF \
	-DSDL_OPENGLES=ON -DSDL_OPENGL=OFF \
	-DSDL_X11=OFF -DSDL_WAYLAND=OFF -DSDL_UNIX_CONSOLE_BUILD=ON -DSDL_ALSA=ON \
	-DSDL_ALSA_SHARED=OFF -DSDL_LIBUDEV=ON -DSDL_HIDAPI=OFF \
	-DSDL_PULSEAUDIO=OFF -DSDL_PIPEWIRE=OFF -DSDL_JACK=OFF
# Only explicit isolated ARMSX2 or PPSSPP Vulkan qualification profiles
# enable Vulkan. Preserve the existing PPSSPP GLES/default behavior.
ifneq ($(filter y,$(BR2_PACKAGE_BANANA_ARMSX2_SDL3_VULKAN) $(BR2_PACKAGE_BANANA_PPSSPP_SA202_VULKAN)),)
BANANA_SDL3_DEPENDENCIES += vulkan-headers vulkan-loader
BANANA_SDL3_CONF_OPTS += -DSDL_VULKAN=ON
else
BANANA_SDL3_CONF_OPTS += -DSDL_VULKAN=OFF
endif

# SDL CMake can silently omit a requested backend when its pkg-config
# prerequisites are missing. Refuse that incomplete qualification build.
define BANANA_SDL3_VERIFY_KMS_CONFIG
	grep -Eq '^SDL_UNIX_CONSOLE_BUILD:[^=]*=ON$$' $(@D)/buildroot-build/CMakeCache.txt
	grep -qx '#define SDL_VIDEO_DRIVER_KMSDRM 1' $(@D)/buildroot-build/CMakeFiles/SDL_build_config.h.intermediate
	grep -qx '#define SDL_VIDEO_OPENGL_ES2 1' $(@D)/buildroot-build/CMakeFiles/SDL_build_config.h.intermediate
	grep -qx '#define SDL_AUDIO_DRIVER_ALSA 1' $(@D)/buildroot-build/CMakeFiles/SDL_build_config.h.intermediate
	if [ "$(BR2_PACKAGE_BANANA_ARMSX2_SDL3_VULKAN)" = y ] || [ "$(BR2_PACKAGE_BANANA_PPSSPP_SA202_VULKAN)" = y ]; then \
		grep -Eq '^SDL_VULKAN:[^=]*=ON$$' $(@D)/buildroot-build/CMakeCache.txt && \
		grep -qx '#define SDL_VIDEO_VULKAN 1' $(@D)/buildroot-build/CMakeFiles/SDL_build_config.h.intermediate; \
	fi
endef
BANANA_SDL3_POST_CONFIGURE_HOOKS += BANANA_SDL3_VERIFY_KMS_CONFIG

$(eval $(cmake-package))
