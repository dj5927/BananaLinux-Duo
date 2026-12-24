################################################################################
#
# retroarch-glsl-shaders
#
################################################################################

# Selected, individually licensed standalone shaders, with new local presets.
# Never fetch or install the full upstream shader/media collection.
RETROARCH_GLSL_SHADERS_VERSION = ce9a41242e27f41e16bc35c28943466cee3e8ff8-banana-selected1
RETROARCH_GLSL_SHADERS_SITE = $(BR2_EXTERNAL_BANANA_PATH)/../system/retroarch-shaders
RETROARCH_GLSL_SHADERS_SITE_METHOD = file
RETROARCH_GLSL_SHADERS_SOURCE = retroarch-glsl-selected-ce9a41242e27f41e16bc35c28943466cee3e8ff8.tar.gz
RETROARCH_GLSL_SHADERS_LICENSE = GPL-2.0+, MIT, public domain (selected GLSL sources and local presets)
RETROARCH_GLSL_SHADERS_LICENSE_FILES = COPYING.GPL-2.0 \
	LICENSE.PRESETS \
	NOTICE.md \
	selected-source-manifest.json \
	crt/shaders/hyllian/crt-hyllian-fast.glsl \
	crt/shaders/torridgristle/ScanlineSimple.glsl \
	crt/shaders/zfast_crt.glsl \
	crt/shaders/zfast_crt_nogeo_svideo.glsl \
	handheld/shaders/color/gba-color.glsl \
	handheld/shaders/color/gbc-color.glsl \
	handheld/shaders/color/nds-color.glsl \
	handheld/shaders/lcd3x.glsl \
	handheld/shaders/sameboy-lcd.glsl \
	handheld/shaders/zfast_lcd.glsl \
	interpolation/shaders/sharp-bilinear-simple.glsl \
	scalehq/shaders/2xScaleHQ.glsl \
	scalehq/shaders/4xScaleHQ.glsl \
	scanlines/shaders/res-independent-scanlines.glsl \
	sharpen/shaders/fast-sharpen.glsl

define RETROARCH_GLSL_SHADERS_INSTALL_TARGET_CMDS
	mkdir -p $(TARGET_DIR)/usr/share/libretro/shaders/glsl
	cp -a $(@D)/crt $(@D)/handheld $(@D)/scalehq $(@D)/scanlines \
		$(@D)/sharpen $(@D)/interpolation $(TARGET_DIR)/usr/share/libretro/shaders/glsl/
	cp -a $(@D)/COPYING.GPL-2.0 $(@D)/LICENSE.PRESETS $(@D)/NOTICE.md \
		$(@D)/selected-source-manifest.json $(TARGET_DIR)/usr/share/libretro/shaders/glsl/
	$(RETROARCH_GLSL_SHADERS_VERTEX_HIGHP)
endef

# Keep shared uniforms and macros at identical precision in both GLES stages.
# The old vertex-only highp rewrite broke six selected shaders, including
# zfast-lcd and sharp-bilinear. Adreno supports highp; the target copy only is
# normalized, preserving exact upstream source archive and license headers.
define RETROARCH_GLSL_SHADERS_VERTEX_HIGHP
	find $(TARGET_DIR)/usr/share/libretro/shaders/glsl -name '*.glsl' -exec sed -i 's/#define COMPAT_PRECISION mediump/#define COMPAT_PRECISION highp/g' {} +
endef

$(eval $(generic-package))
