# Exact SM common Qt package qualification only. The parent userspace gate
# has already rejected all hardware/board/kernel/firmware/image targets.
ifneq ($(words $(MAKECMDGOALS)),1)
$(error SM7750 Qt runtime requires one exact qualification goal)
endif
ifneq ($(BR2_BANANA_SM7750_BETA3_CANDIDATE):$(BR2_PACKAGE_QT6BASE_BANANA_WAYLAND_RUNTIME):$(BR2_DOWNLOAD_FORCE_CHECK_HASHES),y:y:y)
$(error SM7750 Qt runtime requires exact opt-in candidate configuration)
endif
# GNU Make 4.3 hit a parser segfault expanding .VARIABLES/foreach across the
# much larger Qt/Wayland graph. Buildroot intentionally clears MAKEOVERRIDES
# before parsing external packages. GNU Make 4.3's automatic original
# command-variable roster is still present: require it and inspect its literal
# assignments (never evaluate their contents or scan all package variables).
ifneq ($(filter command line override,$(origin MAKEOVERRIDES) $(origin MAKEFLAGS)),)
$(error SM7750 Qt runtime rejects overridden Make command-line controls)
endif
# Buildroot preserves the actual Make version in RUNNING_MAKE_VERSION before
# the separately named target/host make package clobbers MAKE_VERSION.
ifneq ($(RUNNING_MAKE_VERSION):$(origin -*-command-variables-*-),4.3:automatic)
$(error SM7750 Qt runtime requires reviewed GNU Make command-variable roster)
endif
ifeq ($(strip $(value -*-command-variables-*-)),)
$(error SM7750 Qt runtime requires nonempty original command-variable roster)
endif
override SM7750_QT_ALLOWED_ARGS := O=% BR_ORIG_UMASK=% BR2_EXTERNAL=% BR2_DL_DIR=% BR2_CCACHE_DIR=% BR2_PRIMARY_SITE=% BR2_BACKUP_SITE=% BR2_CMAKE_CANDIDATES=% BR2_JLEVEL=% SM7750_QT_RUNTIME_OPT_IN=% SM7750_QT_REVIEWED_LEGAL_SHA256=%
ifneq ($(filter-out $(SM7750_QT_ALLOWED_ARGS),$(value -*-command-variables-*-)),)
$(error SM7750 Qt runtime rejects command line target/source overrides)
endif
ifneq ($(origin BR2_PRIMARY_SITE):$(origin BR2_BACKUP_SITE):$(strip $(BR2_PRIMARY_SITE)$(BR2_BACKUP_SITE)),command line:command line:)
$(error SM7750 Qt runtime refuses fallback source mirrors)
endif
ifneq ($(origin BR2_CMAKE_CANDIDATES):$(strip $(BR2_CMAKE_CANDIDATES)),command line:)
$(error SM7750 Qt runtime requires pinned host-cmake)
endif
ifneq ($(strip $(BR2_CMAKE_HOST_DEPENDENCY)):$(BR2_CMAKE),host-cmake:$(HOST_DIR)/bin/cmake)
$(error SM7750 Qt runtime did not resolve pinned host-cmake)
endif
SM7750_QT_RUNTIME_ROOTS := qt6base qt6multimedia qt6shadertools mesa3d-adreno vulkan-loader vulkan-tools xkeyboard-config
SM7750_QT_RUNTIME_GATE := $(BR2_EXTERNAL_BANANA_PATH)/../tools/sm7750/qt-runtime-gate.py

ifeq ($(MAKECMDGOALS),sm7750-common-qt-runtime-legal-info)
ifneq ($(SM7750_QT_RUNTIME_OPT_IN):$(strip $(SM7750_QT_REVIEWED_LEGAL_SHA256)),source-legal-only-v1:)
$(error SM7750 Qt runtime legal-info requires exact legal-only scope)
endif
SM7750_QT_RUNTIME_CHECK := $(shell python3 -B "$(SM7750_QT_RUNTIME_GATE)" legal "$(BR2_CONFIG)" "$(abspath $(BR2_EXTERNAL_BANANA_PATH)/..)" "$(TOPDIR)")
ifneq ($(SM7750_QT_RUNTIME_CHECK),PASS)
$(error SM7750 Qt runtime exact source/byte plan missing or invalid)
endif
.PHONY: sm7750-common-qt-runtime-legal-info
sm7750-common-qt-runtime-legal-info: legal-info-prepare $(addsuffix -all-legal-info,$(SM7750_QT_RUNTIME_ROOTS))
else ifeq ($(MAKECMDGOALS),sm7750-common-qt-runtime-compile)
ifneq ($(SM7750_QT_RUNTIME_OPT_IN):$(origin BR2_JLEVEL):$(BR2_JLEVEL),reviewed-private-package-compile-v1:command line:2)
$(error SM7750 Qt runtime compile requires exact reviewed private scope and two jobs)
endif
# Only hexadecimal bytes may be passed to the shell; Python checks length
# and compares the full hash to the independent actual legal receipt.
SM7750_QT_SHA_NONHEX := $(subst 0,,$(subst 1,,$(subst 2,,$(subst 3,,$(subst 4,,$(subst 5,,$(subst 6,,$(subst 7,,$(subst 8,,$(subst 9,,$(subst a,,$(subst b,,$(subst c,,$(subst d,,$(subst e,,$(subst f,,$(SM7750_QT_REVIEWED_LEGAL_SHA256)))))))))))))))))
ifneq ($(SM7750_QT_SHA_NONHEX),)
$(error SM7750 Qt runtime legal SHA must be hexadecimal)
endif
ifeq ($(SM7750_QT_REVIEWED_LEGAL_SHA256),)
$(error SM7750 Qt runtime compile requires an independently reviewed legal SHA)
endif
SM7750_QT_RUNTIME_CHECK := $(shell python3 -B "$(SM7750_QT_RUNTIME_GATE)" compile "$(BR2_CONFIG)" "$(abspath $(BR2_EXTERNAL_BANANA_PATH)/..)" "$(TOPDIR)" "$(SM7750_QT_REVIEWED_LEGAL_SHA256)")
ifneq ($(SM7750_QT_RUNTIME_CHECK),PASS)
$(error SM7750 Qt runtime actual reviewed legal byte receipt missing or invalid)
endif
.PHONY: sm7750-common-qt-runtime-compile
sm7750-common-qt-runtime-compile: $(SM7750_QT_RUNTIME_ROOTS)
endif
