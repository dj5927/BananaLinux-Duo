# Exact libmgba API used by kyannon/gba-ds 1.9.1 scripts/mgba-options.sh.
# Build the stock version (upstream supports MGBA_PATCHES=0), with its
# private static dependencies. No changes to RetroArch's mGBA core.
BANANA_GBADS_MGBA_VERSION = 143adf5aa2a60c6036810b0cd72445e13d74b0e6
BANANA_GBADS_MGBA_SITE = $(call github,mgba-emu,mgba,$(BANANA_GBADS_MGBA_VERSION))
BANANA_GBADS_MGBA_LICENSE = MPL-2.0
BANANA_GBADS_MGBA_LICENSE_FILES = LICENSE
BANANA_GBADS_MGBA_SUPPORTS_IN_SOURCE_BUILD = NO
BANANA_GBADS_MGBA_CMAKE_BACKEND = make
BANANA_GBADS_MGBA_INSTALL_STAGING = NO
BANANA_GBADS_MGBA_INSTALL_TARGET = NO
BANANA_GBADS_MGBA_CONF_OPTS = -DLIBMGBA_ONLY=OFF -DBUILD_STATIC=ON \
	-DBUILD_SHARED=OFF -DBUILD_LTO=OFF -DBUILD_SDL=OFF -DBUILD_QT=OFF \
	-DBUILD_LIBRETRO=OFF -DBUILD_GL=OFF -DBUILD_GLES2=OFF -DBUILD_GLES3=OFF \
	-DBUILD_PERF=OFF -DBUILD_TEST=OFF -DBUILD_SUITE=OFF -DBUILD_CINEMA=OFF \
	-DBUILD_ROM_TEST=OFF -DBUILD_UPDATER=OFF -DBUILD_HEADLESS=OFF \
	-DBUILD_PYTHON=OFF -DUSE_EPOXY=OFF -DENABLE_DEBUGGERS=OFF \
	-DENABLE_GDB_STUB=OFF -DUSE_EDITLINE=OFF -DUSE_SQLITE3=OFF -DUSE_ELF=OFF \
	-DUSE_LZMA=ON -DUSE_ZLIB=ON -DUSE_PNG=OFF -DUSE_LIBZIP=OFF \
	-DUSE_MINIZIP=OFF -DUSE_FFMPEG=OFF -DUSE_LUA=OFF -DUSE_JSON_C=OFF \
	-DUSE_DISCORD_RPC=OFF -DUSE_FREETYPE=OFF -DM_CORE_GB=ON \
	-DENABLE_SCRIPTING=OFF -DDISABLE_DEPS=OFF \
	-DCMAKE_DISABLE_FIND_PACKAGE_ZLIB=ON -DCMAKE_DISABLE_FIND_PACKAGE_PkgConfig=ON
BANANA_GBADS_MGBA_BUILD_OPTS = --target mgba zlibstatic

# The strict SM A53 source-only lane pins host CMake4.2.3; do not change
# the older Lite profile or globally relax CMake policies.
ifeq ($(BR2_BANANA_SM7750_SA_SOURCE_WITNESS),y)
BANANA_GBADS_MGBA_LICENSE = MPL-2.0, BSD-3-Clause (inih), Zlib (vendored zlib), Public domain (selected LZMA SDK)
BANANA_GBADS_MGBA_LICENSE_FILES += \
	src/third-party/zlib/README \
	src/third-party/zlib/zlib.h \
	src/third-party/inih/LICENSE.txt \
	src/third-party/lzma/7z.h \
	src/third-party/lzma/7zVersion.h \
	src/third-party/lzma/7zAlloc.c \
	src/third-party/lzma/7zArcIn.c \
	src/third-party/lzma/7zBuf.c \
	src/third-party/lzma/7zBuf2.c \
	src/third-party/lzma/7zCrc.c \
	src/third-party/lzma/7zCrcOpt.c \
	src/third-party/lzma/7zDec.c \
	src/third-party/lzma/CpuArch.c \
	src/third-party/lzma/Delta.c \
	src/third-party/lzma/LzmaDec.c \
	src/third-party/lzma/Lzma2Dec.c \
	src/third-party/lzma/Bra.c \
	src/third-party/lzma/Bra86.c \
	src/third-party/lzma/BraIA64.c \
	src/third-party/lzma/Bcj2.c \
	src/third-party/lzma/Ppmd7.c \
	src/third-party/lzma/Ppmd7Dec.c \
	src/third-party/lzma/7zFile.c \
	src/third-party/lzma/7zStream.c
define BANANA_GBADS_MGBA_SM_ZLIB_CMAKE4_POLICY
	/usr/bin/python3 -B "$(BANANA_GBADS_MGBA_PKGDIR)/fix-sm7750-vendored-zlib-cmake.py" "$(@D)"
endef
BANANA_GBADS_MGBA_POST_PATCH_HOOKS += BANANA_GBADS_MGBA_SM_ZLIB_CMAKE4_POLICY
endif
$(eval $(cmake-package))
