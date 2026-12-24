################################################################################
# Kairo98 v1.6.3, native BananaFront adapter.
# The corresponding source archive contains the 21/W snapshot, ymfm and native
# host/CHD inputs plus our changes. Android app code and artwork are not built.
################################################################################
LIBRETRO_KAIRO98_VERSION = 1.6.3-1
LIBRETRO_KAIRO98_SOURCE = kairo98-banana-native-$(LIBRETRO_KAIRO98_VERSION).tar.gz
LIBRETRO_KAIRO98_SITE = $(BR2_EXTERNAL_BANANA_PATH)/../system/kairo98
LIBRETRO_KAIRO98_SITE_METHOD = file
LIBRETRO_KAIRO98_LICENSE = GPL-2.0-or-later, BSD-2-Clause, BSD-3-Clause, MIT, public domain, Unlicense, MIT-0
LIBRETRO_KAIRO98_LICENSE_FILES = COPYING LICENSE.md shared/COPYING docs/source-import.md third_party/shinonome/AUTHORS third_party/np21w/LICENSES/LICENSE.TXT third_party/ymfm/LICENSE third_party/spleen/LICENSE third_party/shinonome/LICENSE docs/licensing.md \
	shared/third_party/libchdr/LICENSE.txt \
	shared/third_party/libchdr/deps/lzma-26.02/LICENSE \
	shared/third_party/libchdr/deps/miniz-3.1.2/NOTICE.txt \
	shared/third_party/libchdr/deps/zstd-1.5.7/LICENSE \
	shared/third_party/libchdr/deps/zstd-1.5.7/NOTICE.txt \
	shared/third_party/libchdr/include/dr_libs/dr_flac.LICENSE.txt
LIBRETRO_KAIRO98_SUBDIR = kairo98/src/main/cpp
LIBRETRO_KAIRO98_CONF_OPTS = -DKAIRO_BANANA_LIBRETRO=ON -DCMAKE_POLICY_VERSION_MINIMUM=3.10 -DKAIRO98_PGO_MODE= -DKAIRO98_PGO_PROFILE= -DKAIRO_SHADERS=OFF
ifneq ($(filter y,$(BR2_BANANA_DUOLITE) $(BR2_BANANA_SM7750_BETA3_CANDIDATE)),)
LIBRETRO_KAIRO98_CONF_OPTS += -DKAIRO_BANANA_LITE_STORAGE_GUARD=ON
endif

define LIBRETRO_KAIRO98_BUILD_CMDS
	$(TARGET_MAKE_ENV) $(BR2_CMAKE) --build $(LIBRETRO_KAIRO98_BUILDDIR) --target kairo98_libretro -j$(PARALLEL_JOBS)
endef

define LIBRETRO_KAIRO98_INSTALL_TARGET_CMDS
	$(INSTALL) -D -m 0755 $(LIBRETRO_KAIRO98_BUILDDIR)/kairo98_libretro.so $(TARGET_DIR)/usr/lib/libretro/kairo98_libretro.so
	$(INSTALL) -D -m 0644 $(@D)/kairo98/src/main/assets/font/kairo98-font.bmp $(TARGET_DIR)/usr/share/banana/kairo98/FONT.BMP
	$(INSTALL) -D -m 0644 $(@D)/COPYING $(TARGET_DIR)/usr/share/licenses/kairo98/COPYING
	$(INSTALL) -D -m 0644 $(@D)/docs/licensing.md $(TARGET_DIR)/usr/share/licenses/kairo98/upstream-notices.md
	$(INSTALL) -D -m 0644 $(@D)/LICENSE.md $(TARGET_DIR)/usr/share/licenses/kairo98/LICENSE.md
	$(INSTALL) -D -m 0644 $(@D)/shared/COPYING $(TARGET_DIR)/usr/share/licenses/kairo98/SHARED-COPYING
	$(INSTALL) -D -m 0644 $(@D)/docs/source-import.md $(TARGET_DIR)/usr/share/licenses/kairo98/source-import.md
	$(INSTALL) -D -m 0644 $(@D)/third_party/shinonome/AUTHORS $(TARGET_DIR)/usr/share/licenses/kairo98/SHINONOME-AUTHORS
	cp -a $(@D)/third_party/np21w/LICENSES $(TARGET_DIR)/usr/share/licenses/kairo98/NP21W-NOTICES
	$(INSTALL) -D -m 0644 $(@D)/third_party/np21w/LICENSES/LICENSE.TXT $(TARGET_DIR)/usr/share/licenses/kairo98/NP21W-LICENSE
	$(INSTALL) -D -m 0644 $(@D)/third_party/ymfm/LICENSE $(TARGET_DIR)/usr/share/licenses/kairo98/YMFM-LICENSE
	$(INSTALL) -D -m 0644 $(@D)/third_party/spleen/LICENSE $(TARGET_DIR)/usr/share/licenses/kairo98/SPLEEN-LICENSE
	$(INSTALL) -D -m 0644 $(@D)/third_party/shinonome/LICENSE $(TARGET_DIR)/usr/share/licenses/kairo98/SHINONOME-LICENSE
	$(INSTALL) -D -m 0644 $(@D)/shared/third_party/libchdr/LICENSE.txt $(TARGET_DIR)/usr/share/licenses/kairo98/LIBCHDR-LICENSE
	$(INSTALL) -D -m 0644 $(@D)/shared/third_party/libchdr/deps/lzma-26.02/LICENSE $(TARGET_DIR)/usr/share/licenses/kairo98/LZMA-LICENSE
	$(INSTALL) -D -m 0644 $(@D)/shared/third_party/libchdr/deps/miniz-3.1.2/NOTICE.txt $(TARGET_DIR)/usr/share/licenses/kairo98/MINIZ-NOTICES
	$(INSTALL) -D -m 0644 $(@D)/shared/third_party/libchdr/deps/zstd-1.5.7/LICENSE $(TARGET_DIR)/usr/share/licenses/kairo98/ZSTD-LICENSE
	$(INSTALL) -D -m 0644 $(@D)/shared/third_party/libchdr/deps/zstd-1.5.7/NOTICE.txt $(TARGET_DIR)/usr/share/licenses/kairo98/ZSTD-NOTICES
	$(INSTALL) -D -m 0644 $(@D)/shared/third_party/libchdr/include/dr_libs/dr_flac.LICENSE.txt $(TARGET_DIR)/usr/share/licenses/kairo98/DR-FLAC-LICENSE
endef
$(eval $(cmake-package))
