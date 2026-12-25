# The common userspace lane never resolves a per-model, kernel or filesystem
# image. Only its explicit private driver can request one target-finalize.
ifneq ($(filter y,$(BR2_BANANA_DUOLITE) $(BR2_BANANA_BOARD_DUO) $(BR2_BANANA_BOARD_DUOLITE_PLUS) $(BR2_LINUX_KERNEL) $(BR2_PACKAGE_RETROID_SM7750_ADRENO_GMU) $(BR2_PACKAGE_RETROID_SM7750_UCM) $(BR2_PACKAGE_ROCKNIX_EXTRA_FIRMWARE) $(BR2_PACKAGE_QCOM_ADRENO_FIRMWARE) $(BR2_PACKAGE_LINUX_FIRMWARE) $(BR2_PACKAGE_EUDEV_MODULE_LOADING)),)
$(error SM7750 common userspace rejects board/kernel/firmware or module activation)
endif
ifneq ($(strip $(TARGETS_ROOTFS) $(call qstrip,$(BR2_ROOTFS_OVERLAY) $(BR2_ROOTFS_PRE_BUILD_SCRIPT) $(BR2_ROOTFS_POST_BUILD_SCRIPT) $(BR2_ROOTFS_POST_FAKEROOT_SCRIPT) $(BR2_ROOTFS_POST_IMAGE_SCRIPT))),)
$(error SM7750 common userspace rejects overlays, hooks and filesystem image targets)
endif
ifeq ($(strip $(MAKECMDGOALS)),)
$(error SM7750 common userspace requires an explicit qualification goal)
endif
# Separate named Qt runtime targets retain every common-board guard above.
# This does not enable the normal compile target, arbitrary package targets,
# firmware or target-finalize; source/actual legal admission is independent.
ifneq ($(filter sm7750-common-weston-headless-legal-info,$(MAKECMDGOALS)),)
include $(BR2_EXTERNAL_BANANA_PATH)/board/retroid-sm7750/weston-headless-legal-gate.mk
else ifneq ($(filter sm7750-common-weston-headless-compile,$(MAKECMDGOALS)),)
include $(BR2_EXTERNAL_BANANA_PATH)/board/retroid-sm7750/weston-headless-compile-gate.mk
else ifneq ($(filter sm7750-common-qt-runtime-legal-info sm7750-common-qt-runtime-compile,$(MAKECMDGOALS)),)
include $(BR2_EXTERNAL_BANANA_PATH)/board/retroid-sm7750/qt-runtime-gate.mk
else
# The public common witness admits only the exact source-fetch and legal-info
# aliases; the normal target-finalize compile gate below remains closed.
ifneq ($(filter sm7750-common-source sm7750-common-legal-info,$(MAKECMDGOALS)),)
ifneq ($(words $(MAKECMDGOALS)),1)
$(error SM7750 source witness requires one exact goal)
endif
ifneq ($(SM7750_COMMON_LEGAL_OPT_IN),source-only-witness-v1)
$(error SM7750 source witness requires explicit source-only opt-in)
endif
ifneq ($(BR2_BANANA_SM7750_BETA3_CANDIDATE),y)
$(error SM7750 source witness requires exact Beta3 candidate profile)
endif
SM7750_COMMON_OTHER_MAKE_VARS := $(filter-out O BR_ORIG_UMASK BR2_EXTERNAL BR2_DL_DIR BR2_CCACHE_DIR BR2_PRIMARY_SITE BR2_BACKUP_SITE BR2_CMAKE_CANDIDATES SM7750_COMMON_LEGAL_OPT_IN,$(.VARIABLES))
ifneq ($(filter command,$(foreach n,$(SM7750_COMMON_OTHER_MAKE_VARS),$(firstword $(origin $(n))))),)
$(error SM7750 source witness refuses command line target/source overrides)
endif
ifneq ($(origin BR2_PRIMARY_SITE):$(origin BR2_BACKUP_SITE):$(strip $(BR2_PRIMARY_SITE)$(BR2_BACKUP_SITE)),command line:command line:)
$(error SM7750 source witness refuses fallback source mirrors)
endif
ifneq ($(origin BR2_CMAKE_CANDIDATES):$(strip $(BR2_CMAKE_CANDIDATES)),command line:)
$(error SM7750 source witness requires pinned host-cmake)
endif
ifneq ($(strip $(BR2_CMAKE_HOST_DEPENDENCY)):$(BR2_CMAKE),host-cmake:$(HOST_DIR)/bin/cmake)
$(error SM7750 source witness did not resolve pinned host-cmake)
endif
SM7750_COMMON_LEGAL_CHECK := $(shell python3 -B "$(BR2_EXTERNAL_BANANA_PATH)/../tools/sm7750/public-common-qualification.py" gate "$(BR2_CONFIG)" "$(BASE_DIR)/sm7750-common-legal-plan.json")
ifneq ($(SM7750_COMMON_LEGAL_CHECK),PASS)
$(error SM7750 exact source-only legal plan missing or invalid)
endif
.PHONY: sm7750-common-source sm7750-common-legal-info
sm7750-common-source: source
sm7750-common-legal-info: legal-info
else ifeq ($(MAKECMDGOALS),sm7750-common-userspace-compile)
# Separate compile-only gate. Source/legal aliases never reach this target.
ifeq ($(BR2_BANANA_SM7750_BETA3_CANDIDATE),y)
ifneq ($(SM7750_COMMON_COMPILE_OPT_IN),owner-clean-target-finalize-only-v1)
$(error SM7750 common compile requires explicit reviewed development-only opt-in)
endif
else
$(error SM7750 common compile requires exact Beta3 candidate profile)
endif
SM7750_COMMON_COMPILE_OTHER_MAKE_VARS := $(filter-out O BR_ORIG_UMASK BR2_EXTERNAL BR2_DL_DIR BR2_CCACHE_DIR BR2_PRIMARY_SITE BR2_BACKUP_SITE BR2_CMAKE_CANDIDATES BR2_JLEVEL SM7750_COMMON_COMPILE_OPT_IN,$(.VARIABLES))
ifneq ($(filter command,$(foreach n,$(SM7750_COMMON_COMPILE_OTHER_MAKE_VARS),$(firstword $(origin $(n))))),)
$(error SM7750 common compile refuses command line target/source overrides)
endif
ifneq ($(origin BR2_PRIMARY_SITE):$(origin BR2_BACKUP_SITE):$(strip $(BR2_PRIMARY_SITE)$(BR2_BACKUP_SITE)),command line:command line:)
$(error SM7750 common compile refuses fallback source mirrors)
endif
ifneq ($(origin BR2_CMAKE_CANDIDATES):$(strip $(BR2_CMAKE_CANDIDATES)),command line:)
$(error SM7750 common compile requires pinned host-cmake)
endif
ifneq ($(strip $(BR2_CMAKE_HOST_DEPENDENCY)):$(BR2_CMAKE),host-cmake:$(HOST_DIR)/bin/cmake)
$(error SM7750 common compile did not resolve pinned host-cmake)
endif
ifneq ($(origin BR2_JLEVEL):$(BR2_JLEVEL),command line:2)
$(error SM7750 common compile requires bounded two-job qualification)
endif
SM7750_COMMON_COMPILE_CHECK := $(shell python3 -B "$(BR2_EXTERNAL_BANANA_PATH)/../tools/sm7750/public-common-build-gate.py" gate "$(BR2_CONFIG)" "$(BASE_DIR)/sm7750-common-userspace-compile-permit.json" "$(abspath $(BR2_EXTERNAL_BANANA_PATH)/..)")
ifneq ($(SM7750_COMMON_COMPILE_CHECK),PASS)
$(error SM7750 common actual legal/rights/compile permit is missing or invalid)
endif
.PHONY: sm7750-common-userspace-compile
sm7750-common-userspace-compile: target-finalize
	python3 -B "$(BR2_EXTERNAL_BANANA_PATH)/../tools/sm7750/audit-common-target.py" "$(TARGET_DIR)" "$(abspath $(BR2_EXTERNAL_BANANA_PATH)/..)"
else ifeq ($(MAKECMDGOALS),sm7750-userspace-stage)
ifeq ($(BR2_BANANA_SM7750_BETA3_CANDIDATE),y)
$(error SM7750 Beta3 parity candidate is config-only until a new exact package lock and model qualification exist)
endif
ifneq ($(SM7750_USERSPACE_OPT_IN),private-nonbooting-v1)
$(error SM7750 userspace staging requires the explicit private qualification opt-in)
endif
# CLI overrides that could make the qualified build write elsewhere or
# substitute locally overridden/unhashed packages are not supported.
SM7750_USERSPACE_OTHER_MAKE_VARS := $(filter-out O BR_ORIG_UMASK BR2_EXTERNAL BR2_DL_DIR BR2_CCACHE_DIR BR2_JLEVEL BR2_CMAKE_CANDIDATES SM7750_USERSPACE_OPT_IN,$(.VARIABLES))
ifneq ($(filter command,$(foreach n,$(SM7750_USERSPACE_OTHER_MAKE_VARS),$(firstword $(origin $(n))))),)
$(error SM7750 rejects command-line target/source-path overrides)
endif
# Buildroot performs its host CMake probe before including external.mk.
# Use the supported, explicit CLI input and check the resulting dependency.
ifneq ($(origin BR2_CMAKE_CANDIDATES):$(strip $(BR2_CMAKE_CANDIDATES)),command line:)
$(error SM7750 userspace staging requires empty BR2_CMAKE_CANDIDATES to select pinned host-cmake)
endif
ifneq ($(strip $(BR2_CMAKE_HOST_DEPENDENCY)):$(BR2_CMAKE),host-cmake:$(HOST_DIR)/bin/cmake)
$(error SM7750 userspace staging did not resolve Buildroot's pinned host-cmake)
endif
SM7750_USERSPACE_CHECK := $(shell python3 -B "$(BR2_EXTERNAL_BANANA_PATH)/board/retroid-sm7750/userspace-qualification.py" check-config "$(BR2_CONFIG)")
ifneq ($(SM7750_USERSPACE_CHECK),PASS)
$(error SM7750 userspace configuration did not match the audited package lock)
endif
.PHONY: sm7750-userspace-stage
sm7750-userspace-stage: target-finalize
	python3 -B "$(BR2_EXTERNAL_BANANA_PATH)/board/retroid-sm7750/userspace-qualification.py" audit-target "$(TARGET_DIR)"
else
ifneq ($(filter-out defconfig olddefconfig show-info printvars banana_retroid_sm7750_userspace_defconfig banana_retroid_sm7750_beta3_public_common_candidate_defconfig,$(MAKECMDGOALS)),)
$(error SM7750 common userspace refuses non-staging build and deployment targets)
endif
endif
endif
