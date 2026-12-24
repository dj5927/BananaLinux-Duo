################################################################################
#
# rocknix-extra-firmware
#
################################################################################

# the commit (and archive hash) ROCKNIX's extra-firmware package pins
ROCKNIX_EXTRA_FIRMWARE_VERSION = 925dfb5efbe5d6c3ca654f81e3e1f367f8492777
ROCKNIX_EXTRA_FIRMWARE_SITE = https://github.com/ROCKNIX/extra-firmware/archive
ROCKNIX_EXTRA_FIRMWARE_SOURCE = $(ROCKNIX_EXTRA_FIRMWARE_VERSION).tar.gz
ROCKNIX_EXTRA_FIRMWARE_LICENSE = PROPRIETARY

ifeq ($(BR2_BANANA_DUOLITE),y)
# The old port copied all of SM6115/. Preserve only the exact Duo paths;
# do not install Mangmi firmware, generic board data or RK3566 amp data.
# The pinned vendor archive does not give a license for these files.
# Buildroot legal-info must not redistribute its source archive. Verify
# vendor rights separately before any public binary/image publication.
ROCKNIX_EXTRA_FIRMWARE_REDISTRIBUTE = NO
ROCKNIX_EXTRA_FIRMWARE_DUO_FILES = \
	ath10k/WCN3990/hw1.0/retroid-duolite/board-2.bin \
	ath10k/WCN3990/hw1.0/retroid-duolite/firmware-5.bin \
	qca/cmbtfw13.tlv qca/retroid-duolite/cmnv13.bin \
	qcom/sm6125/a610_zap.mbn qcom/sm6125/aw883xx_acf.bin \
	qcom/sm6125/adsp.mbn qcom/sm6125/adspr.jsn \
	qcom/sm6125/adsps.jsn qcom/sm6125/adspua.jsn \
	qcom/sm6125/modem.mbn qcom/sm6125/modemr.jsn \
	qcom/sm6125/modemuw.jsn qcom/sm6125/wlanmdsp.mbn

define ROCKNIX_EXTRA_FIRMWARE_INSTALL_TARGET_CMDS
	set -e; for f in $(ROCKNIX_EXTRA_FIRMWARE_DUO_FILES); do \
		test -s "$(@D)/SM6115/$$f"; \
		$(INSTALL) -D -m 0644 "$(@D)/SM6115/$$f" "$(TARGET_DIR)/lib/firmware/$$f"; \
	done
endef
else
define ROCKNIX_EXTRA_FIRMWARE_INSTALL_TARGET_CMDS
	$(INSTALL) -D -m 0644 $(@D)/RK3566/aw88166_acf.bin $(TARGET_DIR)/lib/firmware/aw88166_acf.bin
endef
endif

$(eval $(generic-package))
