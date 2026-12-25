################################################################################
# Native Kyuhachi: opt-in only; never imported from a donor device image.
################################################################################
BANANA_KYUHACHI_VERSION = 0.8.1-banana-0.7.53
BANANA_KYUHACHI_SOURCE = Kyuhachi-X-0.8.1-BananaOS-0.7.53-corresponding-source.tar.gz
BANANA_KYUHACHI_SITE = https://github.com/dj5927/BananaLinux/releases/download/v0.7.53
BANANA_KYUHACHI_LICENSE = GPL-2.0+, LGPL-2.1, SIL OFL 1.1, Zlib, CC0-1.0, BSD
BANANA_KYUHACHI_LICENSE_FILES = kyuhachi-x-0.8.1-linux/LICENSE kyuhachi-x-0.8.1-linux/NOTICE.md kyuhachi-x-0.8.1-linux/licenses/FluidSynth_AUTHORS.txt kyuhachi-x-0.8.1-linux/licenses/FluidSynth_LICENSE_LGPL-2.1.txt kyuhachi-x-0.8.1-linux/res/fonts/menu/LICENSE_Galmuri_OFL.md kyuhachi-x-0.8.1-linux/res/fonts/menu/OFL_MGalmuri.txt kyuhachi-x-0.8.1-linux/legacy/work_t52i/shinonome16_LICENSE.txt
BANANA_KYUHACHI_DEPENDENCIES = host-python3 sdl2 alsa-lib fluidsynth freetype libpng libvorbis opus zlib libgles
BANANA_KYUHACHI_RUNTIME = /usr/lib/banana/kyuhachix/runtime-0.8.1-duolite
BANANA_KYUHACHI_ADAPTER = $(BR2_EXTERNAL_BANANA_PATH)/../tools/duolite/build-kyuhachi.py

define BANANA_KYUHACHI_BUILD_CMDS
	cd $(@D) && $(TARGET_MAKE_ENV) $(TARGET_CONFIGURE_OPTS) \
		KH_STAGING="$(STAGING_DIR)" KH_JOBS="$(PARALLEL_JOBS)" \
		$(HOST_DIR)/bin/python3 -B "$(BANANA_KYUHACHI_ADAPTER)" build
endef

ifeq ($(BR2_BANANA_SM7750_SA_SOURCE_WITNESS),y)
# Existing source build keeps the strict Lite-entry denial; only a source
# ELF witness, no selected runtime or trial-ready marker is installed.
BANANA_KYUHACHI_INSTALL_TARGET = NO
endif

define BANANA_KYUHACHI_INSTALL_TARGET_CMDS
	$(HOST_DIR)/bin/python3 -B "$(BANANA_KYUHACHI_ADAPTER)" install "$(@D)" "$(TARGET_DIR)"
endef
$(eval $(generic-package))
