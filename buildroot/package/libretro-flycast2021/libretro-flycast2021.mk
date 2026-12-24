# SPDX-License-Identifier: GPL-2.0-or-later
# Dormant candidate; separate registry admission proof required.
LIBRETRO_FLYCAST2021_VERSION = 603814c9f73b773c455d9a497f389d2f93a257fd
LIBRETRO_FLYCAST2021_SITE = $(call github,metallic77,flycast,$(LIBRETRO_FLYCAST2021_VERSION))
LIBRETRO_FLYCAST2021_LICENSE = GPL-2.0 (CDIrip-derived parser), GPL-2.0-or-later, LGPL-2.1-or-later, BSD-3-Clause, BSD-2-Clause, MIT, Zlib (provisional; remaining modem/data and whole-source audit before release)
LIBRETRO_FLYCAST2021_LICENSE_FILES = LICENSE core/deps/libchdr/LICENSE.txt core/deps/miniupnpc/LICENSE core/deps/picotcp/COPYING core/deps/picotcp/LICENSE.GPLv2 core/reios/banana-neep-source/README.jmk core/deps/banana-notices/CDIrip-author-copyright.txt core/deps/banana-notices/GLM-0.9.9.5-MIT.txt core/deps/banana-notices/LGPL-2.1.txt
LIBRETRO_FLYCAST2021_DEPENDENCIES = retroarch libegl libgles host-python3

define LIBRETRO_FLYCAST2021_PREPARE
	$(SED) -e '/^LDFLAGS[[:space:]]*:=[[:space:]]*$$/d' -e '/^CFLAGS[[:space:]]*:=[[:space:]]*$$/d' -e '/^CXXFLAGS[[:space:]]*:=[[:space:]]*$$/d' $(@D)/Makefile
	$(SED) 's/define CORE_OPTION_NAME "reicast"/define CORE_OPTION_NAME "flycast2021"/' $(@D)/core/libretro/libretro_core_option_defines.h
	$(INSTALL) -m 0644 $(BR2_EXTERNAL_BANANA_PATH)/board/duolite/rocknix-dc-saturn/banana-blank-vmu.h $(@D)/core/hw/maple/banana-blank-vmu.h
	$(HOST_DIR)/bin/python3 $(BR2_EXTERNAL_BANANA_PATH)/board/duolite/rocknix-dc-saturn/prepare-flycast2021-blank-vmu.py $(@D)
	$(HOST_DIR)/bin/python3 $(BR2_EXTERNAL_BANANA_PATH)/board/duolite/rocknix-dc-saturn/prepare-flycast2021-neep.py $(@D)
	$(HOST_DIR)/bin/python3 $(BR2_EXTERNAL_BANANA_PATH)/board/duolite/rocknix-dc-saturn/prepare-flycast2021-dreamcast-only.py $(@D)
	$(INSTALL) -D -m 0644 $(BR2_EXTERNAL_BANANA_PATH)/board/duolite/rocknix-dc-saturn/flycast-notices/CDIrip-author-copyright.txt $(@D)/core/deps/banana-notices/CDIrip-author-copyright.txt
	$(INSTALL) -D -m 0644 $(BR2_EXTERNAL_BANANA_PATH)/board/duolite/rocknix-dc-saturn/flycast-notices/GLM-0.9.9.5-MIT.txt $(@D)/core/deps/banana-notices/GLM-0.9.9.5-MIT.txt
	$(INSTALL) -D -m 0644 $(BR2_EXTERNAL_BANANA_PATH)/board/duolite/rocknix-dc-saturn/flycast-notices/LGPL-2.1.txt $(@D)/core/deps/banana-notices/LGPL-2.1.txt
endef
LIBRETRO_FLYCAST2021_POST_PATCH_HOOKS += LIBRETRO_FLYCAST2021_PREPARE

define LIBRETRO_FLYCAST2021_BUILD_CMDS
	test "$(BR2_BANANA_DUOLITE)" = y
	$(TARGET_MAKE_ENV) CFLAGS="$(TARGET_CFLAGS) -I$(@D)/core/deps/zlib" CXXFLAGS="$(TARGET_CXXFLAGS) -I$(@D)/core/deps/zlib" LDFLAGS="$(TARGET_LDFLAGS)" \
		$(MAKE) -C $(@D) platform=arm64 ARCH=aarch64 FORCE_GLES=1 HAVE_VULKAN=0 HAVE_OPENMP=0 HAVE_TEXUPSCALE=0 HAVE_LTCG=0 \
		CC="$(TARGET_CC)" CXX="$(TARGET_CXX)" CC_AS="$(TARGET_CC)" AR="$(TARGET_AR)" GIT_VERSION=603814c
	test -z "$$(find $(@D) -path '*/xbrz/*' -name '*.o' -print -quit)"
endef
define LIBRETRO_FLYCAST2021_INSTALL_TARGET_CMDS
	$(INSTALL) -D -m 0644 $(@D)/flycast_libretro.so $(TARGET_DIR)/usr/lib/libretro/flycast2021_libretro.so
endef
$(eval $(generic-package))
