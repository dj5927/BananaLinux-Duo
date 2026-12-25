# Strict private named Weston legal-only scope. No package compile or image.
ifneq ($(MAKECMDGOALS),sm7750-common-weston-headless-legal-info)
$(error SM7750 private Weston legal requires one exact qualification goal)
endif
ifneq ($(BR2_BANANA_SM7750_BETA3_CANDIDATE):$(BR2_PACKAGE_QT6BASE_BANANA_WAYLAND_RUNTIME):$(BR2_PACKAGE_WESTON_BANANA_PARENT_PIXMAN):$(BR2_DOWNLOAD_FORCE_CHECK_HASHES),y:y:y:y)
$(error SM7750 private Weston legal requires exact candidate profile)
endif
ifneq ($(filter command line override,$(origin MAKEOVERRIDES) $(origin MAKEFLAGS)),)
$(error SM7750 private Weston rejects overridden Make command-line controls)
endif
ifneq ($(RUNNING_MAKE_VERSION):$(origin -*-command-variables-*-),4.3:automatic)
$(error SM7750 private Weston requires reviewed GNU Make command-variable roster)
endif
ifeq ($(strip $(value -*-command-variables-*-)),)
$(error SM7750 private Weston original command-variable roster missing)
endif
override SM7750_WESTON_LEGAL_ALLOWED_ARGS := O=% BR_ORIG_UMASK=% BR2_EXTERNAL=% BR2_DL_DIR=% BR2_CCACHE_DIR=% BR2_PRIMARY_SITE=% BR2_BACKUP_SITE=% BR2_CMAKE_CANDIDATES=% SM7750_WESTON_HEADLESS_LEGAL_OPT_IN=%
ifneq ($(filter-out $(SM7750_WESTON_LEGAL_ALLOWED_ARGS),$(value -*-command-variables-*-)),)
$(error SM7750 private Weston rejects command line overrides)
endif
ifneq ($(origin BR2_PRIMARY_SITE):$(origin BR2_BACKUP_SITE):$(strip $(BR2_PRIMARY_SITE)$(BR2_BACKUP_SITE)),command line:command line:)
$(error SM7750 private Weston refuses fallback source mirrors)
endif
ifneq ($(origin BR2_CMAKE_CANDIDATES):$(strip $(BR2_CMAKE_CANDIDATES)),command line:)
$(error SM7750 private Weston requires pinned host-cmake)
endif
ifneq ($(strip $(BR2_CMAKE_HOST_DEPENDENCY)):$(BR2_CMAKE),host-cmake:$(HOST_DIR)/bin/cmake)
$(error SM7750 private Weston did not resolve pinned host-cmake)
endif
ifneq ($(SM7750_WESTON_HEADLESS_LEGAL_OPT_IN),source-legal-only-v1)
$(error SM7750 private Weston legal requires explicit legal-only opt-in)
endif
SM7750_WESTON_HEADLESS_LEGAL_CHECK := $(shell python3 -B "$(BR2_EXTERNAL_BANANA_PATH)/../tools/duolite/qt-headless-bridge/verify-legal-input.py" "$(BR2_CONFIG)" "$(abspath $(BR2_EXTERNAL_BANANA_PATH)/..)" "$(TOPDIR)")
ifneq ($(SM7750_WESTON_HEADLESS_LEGAL_CHECK),PASS)
$(error SM7750 private Weston exact source/byte plan missing or invalid)
endif
.PHONY: sm7750-common-weston-headless-legal-info
sm7750-common-weston-headless-legal-info: legal-info-prepare weston-all-legal-info

