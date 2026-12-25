################################################################################
#
# bananads: BananaDS, the DS emulator on melonDS's core (docs/EMULATORS.md). It lives in the SuperDrastic
# repository under bananads/ (CMake); its build fetches melonDS at configure time, which Buildroot's offline build
# step can't, so melonDS is a second download here (the commit BananaDS pins, BANANADS_MELONDS_COMMIT in its
# CMakeLists.txt) and BananaDS's patches to it (bananads/patches/melonds) are applied by Buildroot's patch step,
# not by BananaDS's CMake (its git apply would skip every file inside another git checkout, as the CI's is).
#
################################################################################

BANANADS_VERSION = b735f96b3acf8bfaba12004c7a7d53a3e95d5355
BANANADS_SITE = https://github.com/Bananalinux/SuperDrastic.git
BANANADS_SITE_METHOD = git
ifneq ($(filter y,$(BR2_BANANA_DUOLITE_BANANADS_NATIVE_PILOT) $(BR2_BANANA_SM7750_SA_SOURCE_WITNESS)),)
# Use the same reviewed content-addressed archive in both package-only and installed Lite pilot.
# RGDS keeps its existing Git source recipe.
BANANADS_SITE = https://github.com/Bananalinux/SuperDrastic/archive
BANANADS_SITE_METHOD = wget
BANANADS_SOURCE = $(BANANADS_VERSION).tar.gz
endif
BANANADS_SUBDIR = bananads
BANANADS_LICENSE = GPL-3.0+
BANANADS_LICENSE_FILES = bananads/LICENSE melonds/LICENSE
# a build folder of its own (bananads/buildroot-build): melonDS's teakra refuses to configure in its source folder
BANANADS_SUPPORTS_IN_SOURCE_BUILD = NO
# libdrm (the panels), ALSA (sound and the microphone), zlib (melonDS)
BANANADS_DEPENDENCIES = libdrm alsa-lib zlib host-pkgconf

BANANADS_MELONDS_VERSION = 906e9ebb27da8c6a715cd7abab4abfe8a8d29427
BANANADS_EXTRA_DOWNLOADS = https://github.com/melonDS-emu/melonDS/archive/$(BANANADS_MELONDS_VERSION).tar.gz

# melonDS beside BananaDS's sources, then BananaDS's patches to it, in order
define BANANADS_MELONDS_EXTRACT
	mkdir -p $(@D)/melonds
	$(call suitable-extractor,$(BANANADS_MELONDS_VERSION).tar.gz) \
		$(BANANADS_DL_DIR)/$(BANANADS_MELONDS_VERSION).tar.gz | \
		$(TAR) --strip-components=1 -C $(@D)/melonds $(TAR_OPTIONS) -
endef
BANANADS_POST_EXTRACT_HOOKS += BANANADS_MELONDS_EXTRACT

define BANANADS_MELONDS_PATCH
	$(APPLY_PATCHES) $(@D)/melonds $(@D)/bananads/patches/melonds \*.patch
endef
BANANADS_POST_PATCH_HOOKS += BANANADS_MELONDS_PATCH

# The handhelds' build (BananaDS's docs/BANANALINUX.md, B1): melonDS's JIT, no SDL window, ALSA, the KMS frontend,
# no LAN play (libenet), tuned for the Cortex-A55 with link-time optimization
# GCC can crash on the bundled profiles with a mismatched build tree. Keep A55 and LTO, and opt in with matching profiles.
BANANA_HANDHELD_PGO ?= off
BANANADS_TARGET_CPU = cortex-a55
BANANADS_TARGET_PGO = $(BANANA_HANDHELD_PGO)
ifeq ($(BR2_BANANA_DUOLITE),y)
BANANADS_TARGET_CPU = cortex-a73
BANANADS_TARGET_PGO = off
# Separate source hook: RG DS/Plus keep their original native frontend byte for byte.
define BANANADS_LITE_DUAL_LEASE_PATCH
	$(APPLY_PATCHES) $(@D) $(BR2_EXTERNAL_BANANA_PATH)/board/duolite/bananads-native 0001-native-dual-lease.patch
	$(APPLY_PATCHES) $(@D) $(BR2_EXTERNAL_BANANA_PATH)/board/duolite/bananads-native 0002-native-raw-save-read-admission.patch
	$(APPLY_PATCHES) $(@D) $(BR2_EXTERNAL_BANANA_PATH)/board/duolite/bananads-native 0003-native-raw-save-transaction.patch
	$(INSTALL) -m 0644 $(BR2_EXTERNAL_BANANA_PATH)/board/duolite/bananads-native/duolite-save-transaction.h $(@D)/bananads/src/duolite-save-transaction.h
	$(INSTALL) -m 0644 $(BR2_EXTERNAL_BANANA_PATH)/board/duolite/bananads-native/duolite-raw-save.h $(@D)/bananads/src/duolite-raw-save.h
	$(INSTALL) -m 0644 $(BR2_EXTERNAL_BANANA_PATH)/board/duolite/bananads-native/duolite-native.h $(@D)/bananads/src/duolite-native.h
endef
BANANADS_POST_PATCH_HOOKS += BANANADS_LITE_DUAL_LEASE_PATCH
else ifeq ($(BR2_BANANA_SM7750_SA_SOURCE_WITNESS),y)
# Compile common source only against SM A53. The Lite dual-lease adapter
# is NOT a model runtime qualification; this lane never installs BananaDS.
BANANADS_TARGET_CPU = cortex-a53
BANANADS_TARGET_PGO = off
endif
BANANADS_CONF_OPTS = \
	-DBANANADS_PGO=$(BANANADS_TARGET_PGO) \
	-DBANANADS_MELONDS_DIR=$(@D)/melonds \
	-DBANANADS_MELONDS_PATCHES=OFF \
	-DBANANADS_JIT=melonds \
	-DBANANADS_SDL=OFF \
	-DBANANADS_ALSA=ON \
	-DBANANADS_KMS=ON \
	-DBANANADS_LAN=OFF \
	-DBANANADS_CPU=$(BANANADS_TARGET_CPU) \
	-DBANANADS_LTO=ON

# link-time optimization needs an archiver that indexes LTO objects: the external toolchain's own gcc-ar and
# gcc-ranlib (host/bin's names for them go through the compiler wrapper)
ifeq ($(BR2_TOOLCHAIN_EXTERNAL),y)
BANANADS_CONF_OPTS += \
	-DCMAKE_AR=$(TOOLCHAIN_EXTERNAL_CROSS)gcc-ar \
	-DCMAKE_RANLIB=$(TOOLCHAIN_EXTERNAL_CROSS)gcc-ranlib
endif

# only the emulator (not the host tests and benchmarks)
BANANADS_MAKE_OPTS = bananads
ifeq ($(BR2_BANANA_DUOLITE_BANANADS_PACKAGE_ONLY),y)
BANANADS_MAKE_OPTS += bananads-tests
BANANADS_INSTALL_TARGET = NO
endif
ifeq ($(BR2_BANANA_SM7750_SA_SOURCE_WITNESS),y)
BANANADS_INSTALL_TARGET = NO
endif

define BANANADS_INSTALL_TARGET_CMDS
	$(INSTALL) -D -m 0755 $(BANANADS_BUILDDIR)/bananads $(TARGET_DIR)/usr/bin/bananads
	$(if $(filter y,$(BR2_BANANA_DUOLITE)), $(INSTALL) -D -m 0644 $(@D)/bananads/LICENSE $(TARGET_DIR)/usr/share/licenses/duolite-bananads/BANANADS-LICENSE)
	$(if $(filter y,$(BR2_BANANA_DUOLITE)), $(INSTALL) -D -m 0644 $(@D)/melonds/LICENSE $(TARGET_DIR)/usr/share/licenses/duolite-bananads/MELONDS-LICENSE)
	$(if $(filter y,$(BR2_BANANA_DUOLITE)),mkdir -p $(TARGET_DIR)/usr/share/banana/duolite; printf '%s\n' 'bananads-native-dual-lease:pilot-v1' > $(TARGET_DIR)/usr/share/banana/duolite/bananads-native-pilot)
endef

$(eval $(cmake-package))
