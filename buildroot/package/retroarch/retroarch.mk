################################################################################
#
# retroarch
#
################################################################################

RETROARCH_VERSION = v1.22.2
RETROARCH_SITE = $(call github,libretro,RetroArch,$(RETROARCH_VERSION))
RETROARCH_LICENSE = GPL-3.0+, CC-BY-4.0 (upstream UI assets), OFL-1.1 (Inter and Nanum Gothic), M+ Fonts Free License, Apache-2.0 (Droid font), Bitstream Vera and Arev font licenses (DejaVu)
RETROARCH_LICENSE_FILES = COPYING
RETROARCH_DEPENDENCIES = host-pkgconf alsa-lib libdrm libegl libgles libgbm freetype zlib xz
ifeq ($(BR2_PACKAGE_HAS_UDEV),y)
RETROARCH_DEPENDENCIES += udev
else
RETROARCH_DEPENDENCIES += libudev-zero
endif

# The joypad autoconfigs live in libretro's own repository, not in RetroArch's tree; its udev driver reads them from
# joypad_autoconfig_dir. The udev/ set is fetched here and installed below (8BitDo, Xbox and PlayStation pads); the
# RG DS's own pad is Banana's file, which wins. Pinned like the other sources.
RETROARCH_JOYPADS_VERSION = f3b62b847ed21939b668b897b18bbc1defbaae05
RETROARCH_EXTRA_DOWNLOADS = \
	https://github.com/libretro/retroarch-joypad-autoconfig/archive/$(RETROARCH_JOYPADS_VERSION).tar.gz

# RGUI's bitmap fonts (libretro/retroarch-assets rgui/font, ~250 KB): without them RetroArch's menu can't be switched to
# Russian, Belarusian, Ukrainian (patch 0005), Chinese, Japanese, Korean, Polish, Czech, Slovak, Turkish, Hungarian or
# Esperanto (it says "missing fonts" and stays in English). Installed in /usr/share/retroarch/assets, the assets folder
# the shipped retroarch.cfg names. Pinned like the other sources.
RETROARCH_ASSETS_VERSION = d9f969054dc7fbb6fa89519036d2b971e0855b51
RETROARCH_RGUI_FONTS = bitmap10x10_eng.bin bitmap10x10_rus.bin bitmap10x10_chn.bin bitmap10x10_jpn.bin \
	bitmap10x10_kor.bin bitmap6x10_eng.bin bitmap6x10_lse.bin
RETROARCH_EXTRA_DOWNLOADS += $(foreach f,$(RETROARCH_RGUI_FONTS),\
	https://raw.githubusercontent.com/libretro/retroarch-assets/$(RETROARCH_ASSETS_VERSION)/rgui/font/$(f))

# Ozone uses its own theme and the monochrome XMB icons even with XMB
# disabled. Korean/Chinese/RTL Ozone fonts are separate from RGUI's bitmaps.
# Exact reviewed non-audio UI subset; the full upstream media archive includes BGM and is not used.
RETROARCH_OZONE_ASSETS_TARBALL = retroarch-ozone-selected-$(RETROARCH_ASSETS_VERSION).tar.gz
RETROARCH_OZONE_ASSETS_SHA256 = 92bfe0a748130ac5f0e49306131acaf4ba55311c17d030ae1440e02b35613b5e
# EXTRA_DOWNLOADS carries the backend prefix itself: file+ selects Buildroot cp, not wget.
RETROARCH_EXTRA_DOWNLOADS += file+file://$(BR2_EXTERNAL_BANANA_PATH)/../system/retroarch-assets/$(RETROARCH_OZONE_ASSETS_TARBALL)
# Complete Hangul coverage for Korean menu labels and library filenames.
RETROARCH_OZONE_KOREAN_FONT_VERSION = f8656d9819bfc7754f09a597410c58825a5efcfc
RETROARCH_OZONE_KOREAN_FONT_SHA256 = 76f45ef4a6bcff344c837c95a7dcc26e017e38b5846d5ae0cdcb5b86be2e2d31
RETROARCH_OZONE_KOREAN_OFL_SHA256 = eeacf16032901d0ed0456876ec77b8f0fda6b3fecec7d972f8543eb602e6c30f
RETROARCH_OZONE_KOREAN_FONT_SITE = https://raw.githubusercontent.com/google/fonts/$(RETROARCH_OZONE_KOREAN_FONT_VERSION)/ofl/nanumgothic
RETROARCH_EXTRA_DOWNLOADS += $(RETROARCH_OZONE_KOREAN_FONT_SITE)/NanumGothic-Regular.ttf $(RETROARCH_OZONE_KOREAN_FONT_SITE)/OFL.txt
RETROARCH_OZONE_PATHS = ozone/regular.ttf ozone/bold.ttf ozone/png/* xmb/monochrome/png/* \
	pkg/chinese-fallback-font.ttf pkg/fallback-font.ttf COPYING notices/*
# Obsolete original Spoqa fallback is excluded: exact Nanum Gothic install below supplies this target path.
RETROARCH_LICENSE_FILES += ozone-assets/COPYING \
	ozone-assets/notices/ASSET-CREDITS.md \
	ozone-assets/notices/Apache-2.0.txt \
	ozone-assets/notices/Inter-v2.5-OFL.txt \
	ozone-assets/notices/README.md \
	ozone-assets/notices/SpoqaHanSans-2-OFL.txt \
	ozone-assets/notices/font-name-records.json \
	ozone-assets/notices/font-notice-evidence.json \
	ozone-assets/notices/fonts__DejaVuSans.LICENSE.txt \
	ozone-assets/notices/fonts__README.md \
	ozone-assets/notices/fonts__mplus-1pLICENSE_E.txt \
	ozone-assets/notices/fonts__mplus-1p_LICENSE_J.txt \
	ozone-assets/notices/ozone__README.md \
	ozone-assets/notices/pkg__chinese-fallback-font.txt \
	ozone-assets/notices/pkg__fallback-font.txt \
	ozone-assets/notices/pkg__korean-fallback-font.txt \
	ozone-assets/notices/selected-source-manifest.json \
	ozone-assets/notices/spoqa-exact-source-witness.json \
	ozone-assets/notices/xmb__monochrome__README.md \
	ozone-assets/notices/NanumGothic-OFL.txt

define RETROARCH_OZONE_ASSETS_EXTRACT
	printf '%s  %s\n' '$(RETROARCH_OZONE_ASSETS_SHA256)' \
		'$(RETROARCH_DL_DIR)/$(RETROARCH_OZONE_ASSETS_TARBALL)' | sha256sum -c -
	mkdir -p $(@D)/ozone-assets
	$(call suitable-extractor,$(RETROARCH_OZONE_ASSETS_TARBALL)) \
		$(RETROARCH_DL_DIR)/$(RETROARCH_OZONE_ASSETS_TARBALL) | \
		$(TAR) --wildcards --strip-components=1 -C $(@D)/ozone-assets $(TAR_OPTIONS) - \
		$(foreach f,$(RETROARCH_OZONE_PATHS),'*/$(f)')
	printf '%s  %s\n' '$(RETROARCH_OZONE_KOREAN_OFL_SHA256)' '$(RETROARCH_DL_DIR)/OFL.txt' | sha256sum -c -
	$(INSTALL) -D -m 0644 $(RETROARCH_DL_DIR)/OFL.txt $(@D)/ozone-assets/notices/NanumGothic-OFL.txt
endef
RETROARCH_POST_EXTRACT_HOOKS += RETROARCH_OZONE_ASSETS_EXTRACT

# what a handheld with two KMS panels and no display server needs (built and linked for aarch64 with these options)
RETROARCH_CONF_OPTS = --prefix=/usr \
	--disable-x11 --disable-wayland --disable-pulse --disable-oss --disable-jack --disable-qt \
	--disable-ffmpeg --disable-sdl --disable-systemd --disable-discord --disable-cdrom \
	--disable-materialui --disable-xmb --enable-ozone --enable-rgui \
	--enable-kms --enable-egl --enable-opengles --enable-opengles3 --enable-alsa --enable-udev --enable-freetype \
	--enable-networking --enable-threads --enable-zlib

ifneq ($(filter y,$(BR2_BANANA_DUOLITE_RA_VULKAN_QUALIFICATION) $(BR2_BANANA_SM7750_RA_VULKAN_COMPILE)),)
RETROARCH_DEPENDENCIES += vulkan-loader vulkan-headers host-python3
# Quickbuild's explicit --enable-glslang forces a system-header probe and
# aborts before its bundled fallback. Keep that probe auto, explicitly enable
# builtin glslang, Vulkan and Slang, and require the existing compiled receipts.
RETROARCH_CONF_OPTS += --enable-vulkan --enable-vulkan_display --enable-builtinglslang --enable-slang --enable-spirv_cross
# Builtin glslang and SPIRV-Cross are compiled from the same pinned RetroArch
# archive. The source files carry their upstream notices; do not fetch shaders/assets.
RETROARCH_LICENSE += , BSD-3-Clause (glslang), MIT (SPIR-V and libretro Vulkan API headers), Apache-2.0 (Vulkan headers, SPIRV-Cross)
RETROARCH_LICENSE_FILES += deps/glslang/glslang/glslang/MachineIndependent/ShaderLang.cpp \
	deps/glslang/glslang/SPIRV/spirv.hpp deps/SPIRV-Cross/LICENSE \
	gfx/include/vulkan/vulkan.h libretro-common/include/libretro_vulkan.h
ifeq ($(BR2_BANANA_DUOLITE_RA_VULKAN_QUALIFICATION),y)
define RETROARCH_DUOLITE_VULKAN_BUILD_RECEIPT
	set -e; for opt in VULKAN VULKAN_DISPLAY GLSLANG BUILTINGLSLANG SLANG SPIRV_CROSS OPENGLES OPENGLES3 KMS; do \
		grep -Eq "^#define[[:space:]]+HAVE_$$opt[[:space:]]+1([[:space:]]*)$$" $(@D)/config.h; \
	done; for obj in gfx/drivers/vulkan.o gfx/common/vulkan_common.o gfx/drivers_context/khr_display_ctx.o \
		gfx/drivers_shader/shader_vulkan.o gfx/drivers_shader/glslang.o \
		deps/glslang/glslang/glslang/MachineIndependent/ShaderLang.o deps/SPIRV-Cross/spirv_cross.o; do \
		test -s "$(@D)/$$obj"; done
	$(TARGET_CROSS)readelf -h $(@D)/retroarch | grep -F AArch64
	$(TARGET_CROSS)strings $(@D)/retroarch | grep -Fx /etc/banana/duolite-ra-vulkan-qualified
	$(TARGET_CROSS)strings $(@D)/retroarch | grep -Fx BANANA_RA_VULKAN_LEASE_ONLY
	$(HOST_DIR)/bin/python3 -B $(BR2_EXTERNAL_BANANA_PATH)/board/duolite/vulkan-qualification/verify-turnip-build.py $(TARGET_DIR)
	@echo "Duo Lite RA Vulkan/Slang and GLES compiled; protected runtime admission remains closed"
endef
RETROARCH_POST_BUILD_HOOKS += RETROARCH_DUOLITE_VULKAN_BUILD_RECEIPT
define RETROARCH_DUOLITE_VULKAN_SOURCE
	$(INSTALL) -m 0644 $(BR2_EXTERNAL_BANANA_PATH)/board/duolite/vulkan-qualification/ra-top-lease.h $(@D)/gfx/common/ra-top-lease.h
	$(APPLY_PATCHES) $(@D) $(BR2_EXTERNAL_BANANA_PATH)/board/duolite/vulkan-qualification '*.patch'
endef
RETROARCH_POST_PATCH_HOOKS += RETROARCH_DUOLITE_VULKAN_SOURCE
RETROARCH_VULKAN_CPPFLAG = -DBANANA_LITE_RA_VULKAN
else ifeq ($(BR2_BANANA_SM7750_RA_VULKAN_COMPILE),y)
define RETROARCH_SM7750_VULKAN_SOURCE
	$(APPLY_PATCHES) $(@D) $(BR2_EXTERNAL_BANANA_PATH)/board/retroid-sm7750/vulkan-patches '*.patch'
endef
RETROARCH_POST_PATCH_HOOKS += RETROARCH_SM7750_VULKAN_SOURCE
RETROARCH_VULKAN_CPPFLAG = -DBANANA_SM7750_RA_VULKAN_BUILD_ONLY
define RETROARCH_SM7750_VULKAN_BUILD_RECEIPT
	set -e; for opt in VULKAN VULKAN_DISPLAY GLSLANG BUILTINGLSLANG SLANG SPIRV_CROSS OPENGLES OPENGLES3 KMS; do \
		grep -Eq "^#define[[:space:]]+HAVE_$$opt[[:space:]]+1([[:space:]]*)$$" $(@D)/config.h; \
	done; for obj in gfx/drivers/vulkan.o gfx/common/vulkan_common.o gfx/drivers_context/khr_display_ctx.o \
		gfx/drivers_shader/shader_vulkan.o gfx/drivers_shader/glslang.o \
		deps/glslang/glslang/glslang/MachineIndependent/ShaderLang.o deps/SPIRV-Cross/spirv_cross.o; do \
		test -s "$(@D)/$$obj"; done
	$(TARGET_CROSS)readelf -h $(@D)/retroarch | grep -F AArch64
	$(TARGET_CROSS)strings $(@D)/retroarch | grep -F "SM7750 Vulkan context denied: model WSI not admitted"
	@echo "SM7750 RA Vulkan/Slang and GLES compiled; all Vulkan context activation denied"
endef
RETROARCH_POST_BUILD_HOOKS += RETROARCH_SM7750_VULKAN_BUILD_RECEIPT
endif
else
RETROARCH_CONF_OPTS += --disable-vulkan
endif

ifeq ($(BR2_BANANA_DUO_FAMILY),y)
RETROARCH_DEPENDENCIES += sdl2
RETROARCH_CONF_OPTS += --enable-sdl2
else
RETROARCH_CONF_OPTS += --disable-sdl2
endif

ifeq ($(BR2_BANANA_DUOLITE),y)
define RETROARCH_DUOLITE_FACE_PATCH
	$(APPLY_PATCHES) $(@D) $(BR2_EXTERNAL_BANANA_PATH)/board/duolite/retroarch-patches '*.patch'
endef
RETROARCH_POST_PATCH_HOOKS += RETROARCH_DUOLITE_FACE_PATCH
else ifeq ($(BR2_BANANA_DUO_SM7750),y)
define RETROARCH_SM7750_FACE_PATCH
	$(APPLY_PATCHES) $(@D) $(BR2_EXTERNAL_BANANA_PATH)/board/retroid-sm7750/retroarch-patches '*.patch'
endef
RETROARCH_POST_PATCH_HOOKS += RETROARCH_SM7750_FACE_PATCH
endif

define RETROARCH_CONFIGURE_CMDS
	cd $(@D) && $(TARGET_CONFIGURE_OPTS) CROSS_COMPILE="$(TARGET_CROSS)" PKG_CONF_PATH="$(PKG_CONFIG_HOST_BINARY)" \
		CFLAGS="$(TARGET_CFLAGS) $(RETROARCH_VULKAN_CPPFLAG)" CXXFLAGS="$(TARGET_CXXFLAGS)" LDFLAGS="$(TARGET_LDFLAGS)" \
		./configure $(RETROARCH_CONF_OPTS)
endef

# Owner-rendered volume receipt shared by BF, RA and the native game menu.
define RETROARCH_INSTALL_BUILD_GAME_HUD
	$(INSTALL) -m 0644 $(BR2_EXTERNAL_BANANA_PATH)/duolite-game-hud.h $(@D)/gfx/duolite-game-hud.h
endef
RETROARCH_POST_PATCH_HOOKS += RETROARCH_INSTALL_BUILD_GAME_HUD

define RETROARCH_BUILD_CMDS
	$(TARGET_MAKE_ENV) $(MAKE) -C $(@D)
endef

# the autoconfig tarball beside RetroArch's sources (Buildroot only downloads it; it is not extracted by itself)
define RETROARCH_JOYPADS_EXTRACT
	mkdir -p $(@D)/joypads
	$(call suitable-extractor,$(RETROARCH_JOYPADS_VERSION).tar.gz) \
		$(RETROARCH_DL_DIR)/$(RETROARCH_JOYPADS_VERSION).tar.gz | \
		$(TAR) --strip-components=1 -C $(@D)/joypads $(TAR_OPTIONS) -
endef
RETROARCH_POST_EXTRACT_HOOKS += RETROARCH_JOYPADS_EXTRACT

# The RG DS and RG DS Plus joypad: two udev autoconfig folders because the boards need different right-stick binds.
# `autoconfig` is the original RG DS's pad with its right stick; `autoconfig-one-stick` is the Plus's (and N64's)
# copy without the input_r_* lines, generated from the same file so the buttons cannot drift apart. The udev
# autoconfigs for pads people plug in (8BitDo, Xbox and PlayStation; libretro/retroarch-joypad-autoconfig's udev/ set)
# go in both folders: run-retroarch points joypad_autoconfig_dir at one of them, and an external pad must still work.
define RETROARCH_INSTALL_TARGET_CMDS
	$(INSTALL) -D -m 0755 $(@D)/retroarch $(TARGET_DIR)/usr/bin/retroarch
	for d in autoconfig autoconfig-one-stick; do \
		mkdir -p $(TARGET_DIR)/usr/share/libretro/$$d/udev; \
	done
	$(INSTALL) -D -m 0644 $(RETROARCH_PKGDIR)/retrogame_joypad.cfg \
		$(TARGET_DIR)/usr/share/libretro/autoconfig/udev/retrogame_joypad.cfg
	sed -e '/^input_r_x_/d' -e '/^input_r_y_/d' $(RETROARCH_PKGDIR)/retrogame_joypad.cfg \
		> $(TARGET_DIR)/usr/share/libretro/autoconfig-one-stick/udev/retrogame_joypad.cfg
	if [ -d $(@D)/joypads/udev ]; then \
		for d in autoconfig autoconfig-one-stick; do \
			find $(@D)/joypads/udev -maxdepth 1 -type f \
				\( -name '8BitDo*' -o -name '*X-Box*' -o -name '*Xbox*' -o -name '*XBOX*' \
				-o -name '*PlayStation*' -o -name '*DualShock*' -o -name '*DualSense*' \
				-o -name '*PS3*' -o -name '*PS4*' -o -name '*PS5*' -o -name '*Sony*' \) \
				-exec $(INSTALL) -m 0644 -t $(TARGET_DIR)/usr/share/libretro/$$d/udev {} + ; \
		done; \
	fi
	mkdir -p $(TARGET_DIR)/usr/lib/libretro
	$(foreach f,$(RETROARCH_RGUI_FONTS),\
		$(INSTALL) -D -m 0644 $(RETROARCH_DL_DIR)/$(f) $(TARGET_DIR)/usr/share/retroarch/assets/rgui/font/$(f)$(sep))
	$(INSTALL) -d $(TARGET_DIR)/usr/share/retroarch/assets/xmb/monochrome
	cp -a $(@D)/ozone-assets/ozone $(@D)/ozone-assets/pkg $(TARGET_DIR)/usr/share/retroarch/assets/
	cp -a $(@D)/ozone-assets/xmb/monochrome/png $(TARGET_DIR)/usr/share/retroarch/assets/xmb/monochrome/
	$(INSTALL) -D -m 0644 $(@D)/ozone-assets/COPYING $(TARGET_DIR)/usr/share/licenses/retroarch-assets/COPYING
	mkdir -p $(TARGET_DIR)/usr/share/licenses/retroarch-assets/notices
	cp -a $(@D)/ozone-assets/notices/. $(TARGET_DIR)/usr/share/licenses/retroarch-assets/notices/
	printf '%s  %s\n' '$(RETROARCH_OZONE_KOREAN_FONT_SHA256)' '$(RETROARCH_DL_DIR)/NanumGothic-Regular.ttf' \
		'$(RETROARCH_OZONE_KOREAN_OFL_SHA256)' '$(RETROARCH_DL_DIR)/OFL.txt' | sha256sum -c -
	$(INSTALL) -D -m 0644 $(RETROARCH_DL_DIR)/NanumGothic-Regular.ttf \
		$(TARGET_DIR)/usr/share/retroarch/assets/pkg/korean-fallback-font.ttf
	$(INSTALL) -D -m 0644 $(RETROARCH_DL_DIR)/OFL.txt $(TARGET_DIR)/usr/share/licenses/retroarch-assets/NanumGothic-OFL.txt
	# the version, for Settings > System > About (RetroArch comes with BananaOS's updates; it has no updater of its own on Linux)
	printf '%s\n' '$(patsubst v%,%,$(RETROARCH_VERSION))' > $(TARGET_DIR)/usr/share/retroarch/version
endef

$(eval $(generic-package))
