################################################################################
# SuperDrastic source-only AArch64 companion compile witness. No installation.
# This independent package keeps the original RGDS recipe unchanged.
################################################################################
DUO_SUPERDRASTIC_WITNESS_VERSION = 38ddea84c8326b3ef298afa0307957fb971e5e39
DUO_SUPERDRASTIC_WITNESS_SOURCE = superdrastic-38ddea84-source-only.tar.gz
DUO_SUPERDRASTIC_WITNESS_SITE = $(BR2_EXTERNAL_BANANA_PATH)/../system/superdrastic-source
DUO_SUPERDRASTIC_WITNESS_SITE_METHOD = file
DUO_SUPERDRASTIC_WITNESS_LICENSE = MIT, public domain
DUO_SUPERDRASTIC_WITNESS_LICENSE_FILES = LICENSE THIRD_PARTY.md src/third_party/rcheevos/LICENSE src/third_party/stb/stb_image.h src/third_party/stb/stb_truetype.h src/third_party/stb/stb_vorbis.c
DUO_SUPERDRASTIC_WITNESS_DEPENDENCIES = libdrm host-python3
DUO_SUPERDRASTIC_WITNESS_INSTALL_TARGET = NO
DUO_SUPERDRASTIC_WITNESS_INSTALL_STAGING = NO
DUO_SUPERDRASTIC_WITNESS_INSTALL_IMAGES = NO
DUO_SUPERDRASTIC_WITNESS_RC = src/third_party/rcheevos
# Match the existing upstream-derived RGDS GCC recipe; avoid re-declaring
# open/open64 with glibc large-file redirects and hidden assert symbols.
DUO_SUPERDRASTIC_WITNESS_CFLAGS = $(filter-out -D_LARGEFILE_SOURCE -D_LARGEFILE64_SOURCE -D_FILE_OFFSET_BITS=64,$(TARGET_CFLAGS)) -DNDEBUG

define DUO_SUPERDRASTIC_WITNESS_BUILD_CMDS
	$(HOST_DIR)/bin/python3 -B $(BR2_EXTERNAL_BANANA_PATH)/package/duo-superdrastic-witness/verify-source.py $(@D) --buildroot-metadata "$(STAGING_SUBDIR)" "$(TARGET_DIR)" "$(STAGING_DIR)" "$(BINARIES_DIR)" "$(HOST_DIR)"
	cd $(@D) && $(HOST_DIR)/bin/python3 src/rast/kerngen.py rast_kern.rebuilt.S && cmp src/rast/rast_kern.S rast_kern.rebuilt.S
	cd $(@D) && \
		mkdir -p obj && \
		DS_VER="$$(cat VERSION)-duo-witness" && \
		SRCS="src/dsflip.c src/shader.c src/audio.c src/ra.c src/ui.c src/volume.c src/cpugov.c src/resume.c src/menu.c src/lang.c src/lid.c \
			$(DUO_SUPERDRASTIC_WITNESS_RC)/src/rc_client.c $(DUO_SUPERDRASTIC_WITNESS_RC)/src/rc_compat.c $(DUO_SUPERDRASTIC_WITNESS_RC)/src/rc_util.c \
			$(DUO_SUPERDRASTIC_WITNESS_RC)/src/rc_version.c $(DUO_SUPERDRASTIC_WITNESS_RC)/src/rcheevos/*.c $(DUO_SUPERDRASTIC_WITNESS_RC)/src/rapi/*.c \
			$(DUO_SUPERDRASTIC_WITNESS_RC)/src/rhash/*.c \
			src/rast/rast.c src/rast/b0.c src/rast/fused.c src/rast/fused_neon.c src/rast/fused_asm.c src/rast/defer.c \
			src/rast/hr.c src/rast/comp.c src/rast/rast_kern.S src/rast/spec/*.c" && \
		printf '%s\n' $$SRCS | xargs -P $(PARALLEL_JOBS) -I{} sh -c ' \
			out="obj/$$(printf "%s" "$$1" | tr / _).o"; \
			exec $(TARGET_CC) $(DUO_SUPERDRASTIC_WITNESS_CFLAGS) -O2 -fPIC -Wall -Wno-unused-function \
				-DDSFLIP_VERSION="\"'"$$DS_VER"'\"" -DRC_DISABLE_LUA -DRC_CLIENT_SUPPORTS_HASH \
				-I$(STAGING_DIR)/usr/include/libdrm -I$(DUO_SUPERDRASTIC_WITNESS_RC)/include -I$(DUO_SUPERDRASTIC_WITNESS_RC)/src -Isrc/third_party/stb \
				-c "$$1" -o "$$out"' _ {} && \
		$(TARGET_CC) $(DUO_SUPERDRASTIC_WITNESS_CFLAGS) -O2 -shared -fPIC -o libsuperdrastic-witness.so obj/*.o $(TARGET_LDFLAGS) -ldrm -lpthread -ldl -lm
	$(HOST_DIR)/bin/python3 -B $(BR2_EXTERNAL_BANANA_PATH)/package/duo-superdrastic-witness/verify-elf.py $(@D)/libsuperdrastic-witness.so $(TARGET_CROSS)readelf "$(STAGING_DIR)"
endef

$(eval $(generic-package))
