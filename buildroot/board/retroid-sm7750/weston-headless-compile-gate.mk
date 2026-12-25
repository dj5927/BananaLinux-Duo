# Exact reviewed SM common Weston-only package compile, no target-finalize.
ifneq ($(MAKECMDGOALS),sm7750-common-weston-headless-compile)
$(error SM7750 private Weston compile requires one exact qualification goal)
endif
ifneq ($(BR2_BANANA_SM7750_BETA3_CANDIDATE):$(BR2_PACKAGE_QT6BASE_BANANA_WAYLAND_RUNTIME):$(BR2_PACKAGE_WESTON_BANANA_PARENT_PIXMAN):$(BR2_DOWNLOAD_FORCE_CHECK_HASHES),y:y:y:y)
$(error SM7750 private Weston compile requires exact candidate profile)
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
override SM7750_WESTON_COMPILE_ALLOWED_ARGS := O=% BR_ORIG_UMASK=% BR2_EXTERNAL=% BR2_DL_DIR=% BR2_CCACHE_DIR=% BR2_PRIMARY_SITE=% BR2_BACKUP_SITE=% BR2_CMAKE_CANDIDATES=% BR2_JLEVEL=% SM7750_WESTON_HEADLESS_COMPILE_OPT_IN=% SM7750_WESTON_REVIEWED_LEGAL_SHA256=%
ifneq ($(filter-out $(SM7750_WESTON_COMPILE_ALLOWED_ARGS),$(value -*-command-variables-*-)),)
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
ifneq ($(SM7750_WESTON_HEADLESS_COMPILE_OPT_IN):$(origin BR2_JLEVEL):$(BR2_JLEVEL),reviewed-private-weston-compile-v1:command line:2)
$(error SM7750 private Weston requires explicit reviewed two-job compile scope)
endif
SM7750_WESTON_SHA_NONHEX := $(subst 0,,$(subst 1,,$(subst 2,,$(subst 3,,$(subst 4,,$(subst 5,,$(subst 6,,$(subst 7,,$(subst 8,,$(subst 9,,$(subst a,,$(subst b,,$(subst c,,$(subst d,,$(subst e,,$(subst f,,$(SM7750_WESTON_REVIEWED_LEGAL_SHA256)))))))))))))))))
ifneq ($(SM7750_WESTON_SHA_NONHEX),)
$(error SM7750 private Weston legal SHA must be hexadecimal)
endif
ifeq ($(SM7750_WESTON_REVIEWED_LEGAL_SHA256),)
$(error SM7750 private Weston compile requires independently reviewed actual legal SHA)
endif
SM7750_WESTON_COMPILE_CHECK := $(shell python3 -B "$(BR2_EXTERNAL_BANANA_PATH)/../tools/duolite/qt-headless-bridge/run-weston-compile.py" --verify-only --out="$(BASE_DIR)" --source="$(abspath $(BR2_EXTERNAL_BANANA_PATH)/..)" --br="$(TOPDIR)" --reviewed-legal-sha256="$(SM7750_WESTON_REVIEWED_LEGAL_SHA256)")
ifneq ($(SM7750_WESTON_COMPILE_CHECK),PASS)
$(error SM7750 private Weston reviewed legal/source bytes missing or invalid)
endif
.PHONY: sm7750-common-weston-headless-compile
sm7750-common-weston-headless-compile: weston

