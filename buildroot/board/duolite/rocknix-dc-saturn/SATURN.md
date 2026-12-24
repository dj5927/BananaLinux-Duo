# Saturn candidate: actual same-pin .41 fixes, not admitted binary

Official ROCKNIX SM6115 Yabadabadoo package pin 953bca61e7d211bdc0428c3cbbebe184a92eb8ea
is the exact RGDS release-source/yabadabadoo base. Its recipe copies
an ARMHF artifact from the arm target even for an aarch64 system. Do
not put ARMHF .so inside ordinary ARM64 RA/BF core store. Native ARM64
Yaba interpreter isn't equivalent to the tested ARMv7 SH2 dynarec.
Lite-only private ARMHF frontend needs kernel compatibility and matching
AArch32 loader/libdrm/glibc/ALSA proof, with no Mali driver. SM7750
A720/A520 has no verified ARMHF compatibility here.

The source staging script verifies exact original archive and unchanged
RGDS DSP/VDP1/VDP2 patch checksums, applies all in order, then ROCKNIX's
exact toolchain patch. Tested on a downloaded independent archive, all
four pass clean. Mock test compiles original post-patch VDP2 writes and
SCSP render router: mode0 mirror + wrap/dirty, mode1/2 separate writes,
DSP default disabled, optional with inactive program, active program
routing. No actual audio waveform/game/VDP1 restore or hardware proof.
VDP1 optional state tail is retained only within this same engine; do
not promise it across engines. The DSP chunk version 5 and DSP mode
private snapshot folder must remain as RGDS did.

For a private future ARMHF build: select pinned matched ARMHF cross
compiler/sysroot; make -C yabause/src/libretro platform=miyoomini with
explicit CC,CXX,CC_AS,AR and ARMv7 hard-float NEON/divide-capable CPU
flags compatible with actual Lite. Preserve DSP default off; no forced
DSP or broad unsafe compiler overrides. Qualify against known lawful
test data and existing private BF owner. Verify separate architecture,
exact notices, user-provided BIOS and saved card/VMU/state integrity.
Do not activate or build this through current ARM64 config.

ROCKNIX modern YabaSanshiro LR pin 39535a6abcad5abf9f71c8b2a7975f005ee12ed6
(libretro/yabause) native arm64 with rockpro64/HAVE_NEON=0. Standalone
Pirry pin 4b7b7721ad9de6039281390762372f364a1f30a6 equals already-existing
RGDS tools/saturn-pirry/build-arm64.sh. That is a different renderer and
engine lineage; no blind RGDS patch transplant. Use previous exact
tools/saturn-pirry/banana-port.patch and donor CMake host bin2c/m68kmake,
ARM64 CMake target, EGL/GLES, USE_VULKAN=OFF, ALSA/OpenAL routing, native
owner verified top lease, exact notices and distinct native save profile.
Actual SA corresponding source/patch compatibility, gameplay and
controller/fullscreen under Adreno still needs cross-link and tests.

The adjacent Flycast package is intentionally unregistered: no central
Kconfig, defconfig, registry or UI change. Downloaded exact source
verified and donor patches zero-fuzz. Generic arm64 build dry-run showed
267 commands, preserved hardening flags and AArch64 recompiler, no
xBRZ or Vulkan in compiled command graph. xBRZ GPL3-only MAME-specific
exception is irrelevant to disabled texture upscaler (HAVE_TEXUPSCALE=0);
a source/archive redistribution should nonetheless preserve all notices.
Complete vendored used-source license audit and actual cross-link
verification remain needed. The Buildroot recipe is not built/shipped,
and no registry route yet exists (no core binaries to qualify). Before
admission require exact ELF64 libretro exports, legal notice inventory,
physical GLES hardware context, save/controller/menu tests and existing
1GiB compressed image slot headroom. No BIOS or ROM files included.
