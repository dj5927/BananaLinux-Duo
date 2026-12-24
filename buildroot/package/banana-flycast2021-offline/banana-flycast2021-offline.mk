# SPDX-License-Identifier: GPL-2.0-or-later
BANANA_FLYCAST2021_OFFLINE_VERSION = 603814c9f73b773c455d9a497f389d2f93a257fd
BANANA_FLYCAST2021_OFFLINE_SITE = $(call github,metallic77,flycast,$(BANANA_FLYCAST2021_OFFLINE_VERSION))
BANANA_FLYCAST2021_OFFLINE_LICENSE = GPL-2.0 (CDIrip-derived parser), GPL-2.0-or-later, LGPL-2.1-or-later, BSD-3-Clause, BSD-2-Clause, MIT, Zlib (compile-only; complete source/notice review still required before release)
BANANA_FLYCAST2021_OFFLINE_LICENSE_FILES = LICENSE core/deps/libchdr/LICENSE.txt core/deps/miniupnpc/LICENSE core/deps/picotcp/COPYING core/deps/picotcp/LICENSE.GPLv2 core/reios/banana-neep-source/README.jmk core/deps/banana-notices/CDIrip-author-copyright.txt core/deps/banana-notices/GLM-0.9.9.5-MIT.txt core/deps/banana-notices/LGPL-2.1.txt
BANANA_FLYCAST2021_OFFLINE_REDISTRIBUTE = NO
BANANA_FLYCAST2021_OFFLINE_INSTALL_TARGET = NO
BANANA_FLYCAST2021_OFFLINE_INSTALL_STAGING = NO
BANANA_FLYCAST2021_OFFLINE_EXTRACT_DEPENDENCIES = host-python3
BANANA_FLYCAST2021_OFFLINE_DEPENDENCIES = host-python3 libegl libgles

define BANANA_FLYCAST2021_OFFLINE_EXTRACT_CMDS
	$(HOST_DIR)/bin/python3 -B "$(BANANA_FLYCAST2021_OFFLINE_PKGDIR)/prepare-source.py" "$(BANANA_FLYCAST2021_OFFLINE_DL_DIR)/$(BANANA_FLYCAST2021_OFFLINE_SOURCE)" "$(@D)" "$(BR2_EXTERNAL_BANANA_PATH)"
endef

define BANANA_FLYCAST2021_OFFLINE_BUILD_CMDS
	test "$(BANANA_FLYCAST2021_COMPILE_ONLY)" = 1
	$(TARGET_MAKE_ENV) CFLAGS="$(TARGET_CFLAGS) -MMD -MP -I$(@D)/core/deps/zlib" CXXFLAGS="$(TARGET_CXXFLAGS) -MMD -MP -I$(@D)/core/deps/zlib" LDFLAGS="$(TARGET_LDFLAGS)" \
	  $(MAKE) -C $(@D) platform=arm64 ARCH=aarch64 FORCE_GLES=1 HAVE_VULKAN=0 HAVE_OPENMP=0 HAVE_TEXUPSCALE=0 HAVE_LTCG=0 ENABLE_MODEM=0 \
	  CC="$(TARGET_CC)" CXX="$(TARGET_CXX)" CC_AS="$(TARGET_CC)" AR="$(TARGET_AR)" GIT_VERSION=603814c
	test -f "$(@D)/flycast_libretro.so"
	test -z "$$(find $(@D) -type f \( -path '*/modem/*.o' -o -path '*/bba/*.o' -o -path '*/xbrz/*.o' -o -path '*/rend/vulkan/*.o' \) -print -quit)"
	$(HOST_DIR)/bin/python3 -B "$(BANANA_FLYCAST2021_OFFLINE_PKGDIR)/verify-build.py" "$(@D)" "$(TARGET_READELF)"
endef
$(eval $(generic-package))
