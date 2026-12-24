BANANA_ARMSX2_SHADERC_VERSION = 2025.4
BANANA_ARMSX2_SHADERC_SOURCE = shaderc-$(BANANA_ARMSX2_SHADERC_VERSION).tar.gz
BANANA_ARMSX2_SHADERC_SITE = https://github.com/google/shaderc/archive/v$(BANANA_ARMSX2_SHADERC_VERSION)
BANANA_ARMSX2_SHADERC_EXTRA_DOWNLOADS = \
	https://github.com/KhronosGroup/glslang/archive/7a47e2531cb334982b2a2dd8513dca0a3de4373d/shaderc-glslang-7a47e2531cb334982b2a2dd8513dca0a3de4373d.tar.gz \
	https://github.com/KhronosGroup/SPIRV-Headers/archive/b824a462d4256d720bebb40e78b9eb8f78bbb305/shaderc-spirv-headers-b824a462d4256d720bebb40e78b9eb8f78bbb305.tar.gz \
	https://github.com/KhronosGroup/SPIRV-Tools/archive/971a7b6e8d7740035bbff089bbbf9f42951ecfd5/shaderc-spirv-tools-971a7b6e8d7740035bbff089bbbf9f42951ecfd5.tar.gz
BANANA_ARMSX2_SHADERC_LICENSE = Apache-2.0, BSD-3-Clause (bundled glslang), MIT (bundled SPIRV-Headers)
BANANA_ARMSX2_SHADERC_LICENSE_FILES = LICENSE third_party/glslang/LICENSE.txt third_party/spirv-headers/LICENSE third_party/spirv-tools/LICENSE
BANANA_ARMSX2_SHADERC_DEPENDENCIES = host-python3
BANANA_ARMSX2_SHADERC_SUPPORTS_IN_SOURCE_BUILD = NO
BANANA_ARMSX2_SHADERC_CONF_OPTS = -DBUILD_SHARED_LIBS=OFF -DCMAKE_POSITION_INDEPENDENT_CODE=ON \
	-DSHADERC_SKIP_TESTS=ON -DSHADERC_SKIP_EXAMPLES=ON -DSHADERC_SKIP_COPYRIGHT_CHECK=ON
BANANA_ARMSX2_SHADERC_BUILD_OPTS = --target shaderc_combined
BANANA_ARMSX2_SHADERC_INSTALL_STAGING = YES
BANANA_ARMSX2_SHADERC_INSTALL_TARGET = NO
# The static library is never installed into the target. In the exact
# development-only profile, preserve its four corresponding notice texts.
ifeq ($(BR2_BANANA_DUOLITE_GPU_SA_DEV_INSTALL),y)
BANANA_ARMSX2_SHADERC_INSTALL_TARGET = YES
define BANANA_ARMSX2_SHADERC_INSTALL_TARGET_CMDS
	/usr/bin/python3 -B $(BR2_EXTERNAL_BANANA_PATH)/board/duolite/gpu-sa-development/install.py shader-notices "$(@D)" "$(TARGET_DIR)" $(BANANA_ARMSX2_SHADERC_LICENSE_FILES)
endef
endif

define BANANA_ARMSX2_SHADERC_EXTRACT_THIRD_PARTY
	mkdir -p $(@D)/third_party/glslang $(@D)/third_party/spirv-headers $(@D)/third_party/spirv-tools
	tar -xzf $(BANANA_ARMSX2_SHADERC_DL_DIR)/shaderc-glslang-7a47e2531cb334982b2a2dd8513dca0a3de4373d.tar.gz --strip-components=1 -C $(@D)/third_party/glslang
	tar -xzf $(BANANA_ARMSX2_SHADERC_DL_DIR)/shaderc-spirv-headers-b824a462d4256d720bebb40e78b9eb8f78bbb305.tar.gz --strip-components=1 -C $(@D)/third_party/spirv-headers
	tar -xzf $(BANANA_ARMSX2_SHADERC_DL_DIR)/shaderc-spirv-tools-971a7b6e8d7740035bbff089bbbf9f42951ecfd5.tar.gz --strip-components=1 -C $(@D)/third_party/spirv-tools
endef
BANANA_ARMSX2_SHADERC_POST_EXTRACT_HOOKS += BANANA_ARMSX2_SHADERC_EXTRACT_THIRD_PARTY

define BANANA_ARMSX2_SHADERC_INSTALL_STAGING_CMDS
	$(INSTALL) -D -m 0644 $(@D)/buildroot-build/libshaderc/libshaderc_combined.a $(STAGING_DIR)/usr/lib/libshaderc_combined.a
	mkdir -p $(STAGING_DIR)/usr/include/shaderc
	cp -p $(@D)/libshaderc/include/shaderc/*.h $(@D)/libshaderc/include/shaderc/*.hpp $(STAGING_DIR)/usr/include/shaderc/
endef

$(eval $(cmake-package))
