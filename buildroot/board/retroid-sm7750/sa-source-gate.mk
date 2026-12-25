# Distinct SM7750 A53 SA source-only lane. Never reaches target-finalize,
# images, owner runtime installation, the old common or the Lite gate.
ifneq ($(words $(MAKECMDGOALS)),1)
$(error SM7750 SA witness requires a single exact goal)
endif
ifneq ($(filter defconfig olddefconfig show-info printvars banana_retroid_sm7750_sa_source_witness_defconfig,$(MAKECMDGOALS)),)
# Metadata only; no package steps. Exact selectors are checked by the
# independent graph observer before any source/legal/compile pin is admitted.
else ifneq ($(filter sm7750-sa-source sm7750-sa-legal-info sm7750-sa-compile,$(MAKECMDGOALS)),)
ifneq ($(BR2_BANANA_SM7750_BETA3_CANDIDATE)$(BR2_BANANA_SM7750_USERSPACE),yy)
$(error SM7750 SA witness requires exact board-neutral common candidate)
endif
SM7750_SA_OTHER_MAKE_VARS := $(filter-out O BR_ORIG_UMASK BR2_EXTERNAL BR2_DL_DIR BR2_CCACHE_DIR BR2_PRIMARY_SITE BR2_BACKUP_SITE BR2_CMAKE_CANDIDATES BR2_JLEVEL BANANA_ARMSX2_SOURCE_CACHE_DIR BANANA_PIRRY_NATIVE_SELECTED_CACHE_DIR SM7750_SA_OPT_IN,$(.VARIABLES))
ifneq ($(filter command,$(foreach n,$(SM7750_SA_OTHER_MAKE_VARS),$(firstword $(origin $(n))))),)
$(error SM7750 SA witness refuses command line target/source overrides)
endif
ifneq ($(origin BR2_PRIMARY_SITE):$(origin BR2_BACKUP_SITE):$(strip $(BR2_PRIMARY_SITE)$(BR2_BACKUP_SITE)),command line:command line:)
$(error SM7750 SA witness refuses fallback source mirrors)
endif
ifneq ($(origin BR2_CMAKE_CANDIDATES):$(strip $(BR2_CMAKE_CANDIDATES)),command line:)
$(error SM7750 SA witness requires pinned host-cmake)
endif
ifneq ($(strip $(BR2_CMAKE_HOST_DEPENDENCY)):$(BR2_CMAKE),host-cmake:$(HOST_DIR)/bin/cmake)
$(error SM7750 SA witness did not resolve pinned host-cmake)
endif
ifneq ($(origin BANANA_ARMSX2_SOURCE_CACHE_DIR):$(abspath $(BANANA_ARMSX2_SOURCE_CACHE_DIR)),command line:$(abspath $(BASE_DIR)/../armsx2-source-cache))
$(error SM7750 SA witness requires exact isolated reviewed ARMSX2 cache location)
endif
ifneq ($(origin BANANA_PIRRY_NATIVE_SELECTED_CACHE_DIR):$(abspath $(BANANA_PIRRY_NATIVE_SELECTED_CACHE_DIR)),command line:$(abspath $(BASE_DIR)/../pirry-selected-source-cache))
$(error SM7750 SA witness requires exact isolated reviewed Pirry source-only cache location)
endif
ifneq ($(origin BR2_DL_DIR):$(abspath $(BR2_DL_DIR)),command line:$(abspath $(BASE_DIR)/../dl))
$(error SM7750 SA witness requires a dedicated exact local archive cache)
endif
ifneq ($(origin BR2_CCACHE_DIR):$(abspath $(BR2_CCACHE_DIR)),command line:$(abspath $(BASE_DIR)/../ccache))
$(error SM7750 SA witness requires a dedicated exact local compile cache)
endif
ifeq ($(MAKECMDGOALS),sm7750-sa-compile)
ifneq ($(SM7750_SA_OPT_IN),private-sm7750-sa-named-compile-only-v1)
$(error SM7750 SA named compile requires explicit reviewed compile-only opt-in)
endif
ifneq ($(origin BR2_JLEVEL):$(BR2_JLEVEL),command line:2)
$(error SM7750 SA named compile requires bounded two-job qualification)
endif
SM7750_SA_PHASE := compile
else
ifneq ($(SM7750_SA_OPT_IN),private-sm7750-sa-source-legal-only-v1)
$(error SM7750 SA source/legal requires exact source-only opt-in)
endif
SM7750_SA_PHASE := source
endif
SM7750_SA_CHECK := $(shell python3 -B "$(BR2_EXTERNAL_BANANA_PATH)/../tools/sm7750/sa-source-gate.py" gate "$(SM7750_SA_PHASE)" "$(BR2_CONFIG)" "$(BASE_DIR)/sm7750-sa-source-plan.json" "$(abspath $(BR2_EXTERNAL_BANANA_PATH)/..)" "$(TOPDIR)")
ifneq ($(SM7750_SA_CHECK),PASS)
$(error SM7750 SA exact reviewed source/actual legal compile permit missing or invalid)
endif
.PHONY: sm7750-sa-source sm7750-sa-legal-info sm7750-sa-compile
sm7750-sa-source: source
sm7750-sa-legal-info: legal-info
# Internal compile-only variables never accepted as command-line overrides.
ifeq ($(SM7750_SA_PHASE),compile)
BANANA_FLYCAST2021_COMPILE_ONLY := 1
BANANA_PIRRY_COMPILE_ONLY := 1
sm7750-sa-compile: banana-ppsspp-sa202-build banana-armsx2-build bananads-build \
	duo-easyrpg-player-build banana-kyuhachi-build banana-gbads-build \
	banana-duckstation-legacy-build banana-pirry-native-build \
	banana-flycast2021-offline-build duo-superdrastic-witness-build libretro-fbneo-build
endif
else
$(error SM7750 SA witness refuses every non-metadata/non-named goal, including install, source, legal-info, target-finalize and images)
endif
