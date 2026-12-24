# Model-specific SM7750 qualification is inspection-only. Independently,
# the board-neutral private userspace profile may request one staging target.
# Generic make, Linux and image goals still fail closed.
ifneq ($(filter y,$(BR2_BANANA_SM7750_QUALIFICATION) $(BR2_BANANA_SM7750_USERSPACE) $(BR2_BANANA_DUO_SM7750) $(BR2_BANANA_BOARD_DUO) $(BR2_BANANA_BOARD_DUOLITE_PLUS)),)
ifneq ($(BR2_BANANA_SM7750_QUALIFICATION):$(BR2_BANANA_DUO_SM7750),y:y)
$(error SM7750 requires the explicit Retroid qualification gate)
endif
# These upstream Buildroot toggles are not model-aware in Kconfig.
ifneq ($(filter y,$(BR2_PACKAGE_ROCKCHIP_MALI) $(BR2_PACKAGE_MESA3D_PANFROST) $(BR2_PACKAGE_LINUX_FIRMWARE) $(BR2_PACKAGE_SDL2_KMSDRM)),)
$(error SM7750 forbidden whole-firmware, foreign-GPU or unsecured KMSDRM package)
endif
ifeq ($(BR2_BANANA_SM7750_USERSPACE),y)
include $(BR2_EXTERNAL_BANANA_PATH)/board/retroid-sm7750/userspace-gate.mk
else
ifneq ($(words $(filter y,$(BR2_BANANA_BOARD_DUO) $(BR2_BANANA_BOARD_DUOLITE_PLUS))),1)
$(error SM7750 requires exactly one model)
endif
ifeq ($(strip $(MAKECMDGOALS)),)
$(error SM7750 is configuration-only; no artifact or image generation)
endif
ifneq ($(filter-out defconfig olddefconfig savedefconfig show-info printvars banana_retroid_duo_qualification_defconfig banana_retroid_duolite_plus_qualification_defconfig,$(MAKECMDGOALS)),)
$(error SM7750 is configuration-only; no artifact or image generation)
endif
endif
endif

include $(sort $(wildcard $(BR2_EXTERNAL_BANANA_PATH)/package/*/*.mk))

# zlib 1.3.2: the old www.zlib.net .tar.xz URL can return an HTML page.
# Use the maintainer's exact release archive; Buildroot's original source
# SHA256 remains mandatory for both target and host variants.
ifeq ($(LIBZLIB_VERSION),1.3.2)
LIBZLIB_SITE = https://github.com/madler/zlib/releases/download/v1.3.2
HOST_LIBZLIB_SITE = $(LIBZLIB_SITE)
endif

# SDL2 with its dummy video driver (Buildroot leaves it out): SuperDrastic runs DraStic with SDL_VIDEODRIVER=dummy and
# draws to the panels itself. Without the driver SDL_Init(VIDEO) fails and DraStic crashes a second in (its benchmark
# table indexed with garbage). The last --enable/--disable wins in configure.
SDL2_CONF_OPTS += --enable-video-dummy
# and its offscreen driver: GL apps made for one window over both panels draw there, and Banana's SDL patch
# (patches/sdl2) puts each frame on the panels (SDL_BANANA_PANELS)
SDL2_CONF_OPTS += --enable-video-offscreen

# The RG DS's drivers that mainline doesn't have, built into the kernel (no module loading before the menu): the
# generic DSI panel driver both panels use, and the ADC joypad driver for the sticks and buttons. Plus the two
# handhelds' device trees, from ROCKNIX (tools/sync-rocknix-hw.sh), with Banana's changes to them (dts-patches: the
# RG DS's panels at 60 Hz). And the RG DS's ICM-42607P IMU (3-axis gyroscope and accelerometer, i2c2 at 0x68), whose
# driver mainline merged in v7.3 and v7.2.7 doesn't have (imu/inv_icm42607): copied in and wired into the IIO tree.
ifneq ($(BR2_BANANA_DUO_FAMILY),y)
BANANA_RGDS = $(BR2_EXTERNAL_BANANA_PATH)/board/rgds
# ROCKNIX's kernel patches, applied as ROCKNIX applies them (patch -p1, fuzz allowed): a few of them were written
# against a slightly different kernel and only fit with fuzz, which Buildroot's own patch step (-F0) refuses
define BANANA_LINUX_ROCKNIX_PATCHES
	for p in $(sort $(wildcard $(BANANA_RGDS)/linux-patches/*.patch)); do \
		echo "Applying $$(basename $$p)"; \
		patch -p1 -N --no-backup-if-mismatch -d $(LINUX_DIR) < $$p || exit 1; \
	done
endef
LINUX_POST_PATCH_HOOKS += BANANA_LINUX_ROCKNIX_PATCHES
define BANANA_LINUX_RGDS_DRIVERS
	cp $(BANANA_RGDS)/kernel/panel-generic-dsi.c $(LINUX_DIR)/drivers/gpu/drm/panel/
	grep -q panel-generic-dsi.o $(LINUX_DIR)/drivers/gpu/drm/panel/Makefile || \
		echo 'obj-$$(CONFIG_DRM_MIPI_DSI) += panel-generic-dsi.o' >> $(LINUX_DIR)/drivers/gpu/drm/panel/Makefile
	cp $(BANANA_RGDS)/kernel/rocknix-singleadc-joypad.c $(BANANA_RGDS)/kernel/rocknix-joypad.h $(BANANA_RGDS)/kernel/banana-joystick-calibration.h $(LINUX_DIR)/drivers/input/joystick/
	grep -q rocknix-singleadc-joypad.o $(LINUX_DIR)/drivers/input/joystick/Makefile || \
		echo 'obj-$$(CONFIG_INPUT_JOYSTICK) += rocknix-singleadc-joypad.o' >> $(LINUX_DIR)/drivers/input/joystick/Makefile
	# the IMU (drivers/iio/imu/inv_icm42607): mainline's v7.3 driver, for the v7.2.7 Banana builds
	cp -r $(BANANA_RGDS)/imu/inv_icm42607 $(LINUX_DIR)/drivers/iio/imu/
	grep -q 'drivers/iio/imu/inv_icm42607/Kconfig' $(LINUX_DIR)/drivers/iio/imu/Kconfig || \
		echo 'source "drivers/iio/imu/inv_icm42607/Kconfig"' >> $(LINUX_DIR)/drivers/iio/imu/Kconfig
	grep -q 'obj-y += inv_icm42607/' $(LINUX_DIR)/drivers/iio/imu/Makefile || \
		echo 'obj-y += inv_icm42607/' >> $(LINUX_DIR)/drivers/iio/imu/Makefile
	cp $(BANANA_RGDS)/dts/*.dts $(LINUX_DIR)/arch/arm64/boot/dts/rockchip/
	for p in $(sort $(wildcard $(BANANA_RGDS)/dts-patches/*.patch)); do \
		patch -p1 -N -d $(LINUX_DIR)/arch/arm64/boot/dts/rockchip < $$p || exit 1; \
	done
	for d in $(notdir $(basename $(wildcard $(BANANA_RGDS)/dts/*.dts))); do \
		grep -q "$$d.dtb" $(LINUX_DIR)/arch/arm64/boot/dts/rockchip/Makefile || \
			echo "dtb-\$$(CONFIG_ARCH_ROCKCHIP) += $$d.dtb" >> $(LINUX_DIR)/arch/arm64/boot/dts/rockchip/Makefile; \
	done
endef
LINUX_POST_PATCH_HOOKS += BANANA_LINUX_RGDS_DRIVERS

# The RTL8821CS's Bluetooth firmware (btrtl, through hci_uart's H5): rtl_bt/rtl8821cs_fw.bin and the config it needs
# for the UART (1.5 Mbaud, flow control), which linux-firmware ships as a link to rtl8761b_config.bin (WHENCE: Link
# rtl_bt/rtl8821cs_config.bin -> rtl8761b_config.bin; Buildroot makes the link once its target is installed).
# Buildroot's Realtek BT options would bring every 87xx/88xx file instead of these two.
ifeq ($(BR2_PACKAGE_BLUEZ5_UTILS)$(BR2_PACKAGE_LINUX_FIRMWARE),yy)
LINUX_FIRMWARE_FILES += rtl_bt/rtl8821cs_fw.bin rtl_bt/rtl8761b_config.bin
LINUX_FIRMWARE_ALL_LICENSE_FILES += LICENCE.rtlwifi_firmware.txt
endif
endif # non-Duo: RK3568 kernel/RTL8821CS firmware only

ifeq ($(BR2_BANANA_DUOLITE),y)
include $(BR2_EXTERNAL_BANANA_PATH)/board/duolite/duolite.mk
# Scoped SDL ALSA recovery implementation; no behavior change in RG DS.
SDL2_CONF_OPTS += CPPFLAGS="$(TARGET_CPPFLAGS) -DSDL_BANANA_DUOLITE=1 -I$(BR2_EXTERNAL_BANANA_PATH)"
endif


# bluez-alsa's codecs beyond Buildroot's options (aptX and aptX HD come with BR2_PACKAGE_LIBOPENAPTX through
# bluez-alsa.mk): LDAC (Sony's encoder, package/ldacbt) and FastStream (SBC-based, no library). Which ones a
# connection may use is the bluetooth script's (Settings > Network > Bluetooth audio: bluealsa -c ...).
ifeq ($(BR2_PACKAGE_BLUEZ_ALSA)$(BR2_PACKAGE_LDACBT),yy)
BLUEZ_ALSA_DEPENDENCIES += ldacbt
BLUEZ_ALSA_CONF_OPTS += --enable-ldac
# Buildroot reads this file after bluez-alsa.mk has been evaluated, so the line above no longer orders the build (the
# CONF_OPTS still apply: they're read when configure runs): ldacbt's staging install made a prerequisite of
# bluez-alsa's configure step directly, or configure didn't find ldacBT-abr.pc
$(BLUEZ_ALSA_TARGET_CONFIGURE): | $(LDACBT_TARGET_INSTALL_STAGING)
endif
ifeq ($(BR2_PACKAGE_BLUEZ_ALSA),y)
BLUEZ_ALSA_CONF_OPTS += --enable-faststream
endif

# Only the exact, explicitly configured owner-clean GPU development root may
# install both inert standalone engines and their SDL3 runtime dependencies.
ifeq ($(BR2_BANANA_DUOLITE_GPU_SA_DEV_INSTALL),y)
ifneq ($(BR2_BANANA_DUOLITE_OWNER_CLEAN_ROOT)$(BR2_PACKAGE_BANANA_PPSSPP_SA202)$(BR2_PACKAGE_BANANA_PPSSPP_SA202_VULKAN)$(BR2_PACKAGE_BANANA_ARMSX2),yyyy)
$(error GPU SA development install requires exact owner-clean PSP Vulkan + ARMSX2 selection)
endif
endif
