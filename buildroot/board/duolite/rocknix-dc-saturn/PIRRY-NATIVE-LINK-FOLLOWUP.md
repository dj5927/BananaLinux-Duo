# Pirry native source link result and next RPATH gate

Private actual run 51418402063, job158880337912, head
2f0415231355076c0dfdc1760315715037b1bf23, artifact17699366237 ZIP
181408 bytes SHA256 f557a22f0af1d9fe99347aff56c19837745d554744c52c75a73db387c404f171.
Independent ZIP CRC and metadata verified. All 19 entries are text
evidence, no ELF or firmware retained. Native Ubuntu ARM64 GCC13.3 /
CMake3.31.6 built complete native 1.6.4 SA, actual devMiyax
dynalib_arm64.s.o, Musashi/native bin2c, libchdr/zlib/JSON and NanoGUI;
recorded ELF SHA21548a7ea28d61734c99b79a8af5f085e201f934a32dbf060ac8f7034cdd6e6e.
Native PIE AArch64, direct zlib/GLESv2/SDL2/PNG/std C++/m/gcc/libc/loader,
not Mali/Vulkan. Source pin and license inventory in artifact, not
yet exact compiler per-file used-source closure.

Actual executable contained a build-dir RUNPATH to the runner's
libchdr-build directory, including trailing empty path component.
Do not install it. Next private build sets CMAKE_SKIP_RPATH=ON; official
CMake documentation confirms this disables runtime path information:
https://cmake.org/cmake/help/v3.31/variable/CMAKE_SKIP_RPATH.html
and must hard-fail if readelf reports RPATH or RUNPATH. This also
applies to eventual separate Lite target-sysroot CMake build, not stock
RGDS script or user firmware. Actual prior dynamic evidence and real
small GCC ELF positive/negative fixtures verified the rejection
predicate; Bash syntax passed. CMake not present in constrained cloud;
actual native CMake re-link remains required in private CI. No claim
that the previous ELF is clean or that this patch built it.

QEMU exact help and version pin worked and no-lease exit2 + untouched
synthetic HOME verified. Offline fresh network namespace, lo only,
all IPv4/v6 tables empty via netlink. No ROM/Bios loaded, no GPU,
actual PCM device, native menu owner or real disk save/play tested.
Prior isolated DSP/VDP CPU/soft framebuffer and Saturn backup
preflight fixtures remain separate, not covered by the full-link CLI
run. GPU VDP1 default renderer texture restore not implemented.

## Actual Beta1 library inventory

Verified official Beta1 root A at actual GPT partition LBA557056,
root SHA cbdf962e35f4cbfb9f62169d0a2b1d87ef716568a9ece857e7e13134ff6d16ab
matches independent receipt. Exact AArch64 SDL2 2.32.10
SHA128a8eb26b56d0e6c2d26d3791ecd6254cf241acec23552b2371a98ecfa7fe4e;
GLESv2.so.2 SHAa8999b6ae7744b1f75f269f157bd4c5e68ae721e4d2a5c02c7736f57132fb71f;
zlib1.3.2 SHA395d494eecded5d4edc2a292e07ead70bea7fc8e94c9bac1f7da962d2656d82f;
PNG16.58.0 SHA4f1f7f8931981f916899e717f6713000076c75480cf42f63f832991c27618ebe;
libasound.so.2.0.0 SHAdc039b8de8998d0a3adb8fc48afe2684f970bd60c60b1d6e68d3d8fd829f2aaf.
PNG version PNG16_0 actual provider. All 31 CI ELF required version
nodes match exact Beta1 providers (19 std C++, 5 libc, 4 libm, 1 each
libgcc, loader and PNG). The five non-PNG libraries are proven byte
identical to exact cached Alpha3 libraries by separate actual Beta1
core-smoke SHA receipt. No actual Pirry candidate target ABI process
launch; CI ELF not retained. SDL/ALSA presence is not native lease,
sound setup or PCM route verification. Dedicated patched SDL2 top
lease and physical Adreno/GLES, lower menu, touch, close/relaunch remain
required, hardware save states still pending.

## Exact embedded font inventory; provenance and remaining gates

* Both actual Pirry fonts match byte-for-byte primary Google AOSP
  https://android.googlesource.com/platform/external/roboto-fonts/+/4f1227ca5072242c161375ec5409a7840f6b41f5/
  2013-07-30 version1.100141. Bold SHA
  9287925cae90ac480804094ff0876832065e2db116470da1f524d79ed9c18b70,
  Regular SHA b2efabca5ea4bc56eea829713706b5cd0788b82aca153bd4adde9b1573933b4f.
  Metadata copyright Google 2012, Christian Robertson/Google, explicit
  Apache-2.0. Primary upstream AUTHORS, CONTRIBUTORS, COPYRIGHT and
  LICENSE preserved unmodified as text in pirry-font-notices/roboto-2013;
  no fonts/binaries added. 2013 repository provides same original TTFs,
  not newer OFL versions; source/notice redistribution obligations and
  any GPL2-only/Apache2 compatibility assessment must be satisfied
  before package activation. Author 2015 open-source article
  https://opensource.googleblog.com/2015/05/roboto-googles-signature-font-is-now.html
  describes later source/toolchain release; do not claim that this exact
  older TTF has a complete modern preferred-source build.
* Actual legacy Entypo.ttf SHA395b3c06111715f2c803d6e7b3b8b65824fccd5a6e67c586d6f4e7cd6f00bb0a
  exactly matches old NanoGUI initial commit
  https://github.com/wjakob/nanogui/tree/0ebdddf4e42d47099868cd44ead99c305b06e606
  resources/entypo.ttf. Metadata names Daniel Bruce, version2.000,
  copyright "Creative Commons CC BY-SA 2012", trademark/author Daniel
  Bruce; no name ID13/14 license version/URL. NanoGUI replaced font with
  Entypo+ in 036f2c0e08e19c33fa4abaf74d3717d7194da397. Current upstream
  NanoGUI font SHA bf1603b743abafff224bfe0ed92a656c51bdbed9f2a060b37e92af5610c9af23
  is DIFFERENT. Current NanoGUI README's CC BY-SA 4.0 and Daniel Bruce's
  later experimental source SIL font grant
  https://github.com/danielbruce/entypo cannot be assigned to exact older
  embedded font without original version-specific confirmation.
  Initial NanoGUI README contains no explicit font license version;
  legacy font attribution now exact, share-alike version/asset source
  and compatibility still unresolved. Do not distribute embedded
  resources until that gate closes or a verified compatible icon
  font/source replacement is implemented and original native menu
  glyphs tested.

Remaining GPL/third-party notice closure includes Eigen, libchdr
embedded flac/zlib, NanoGUI/NanoVG, pugixml, rcheevos and exact used
source/compiled generated assets. No physical device, ROM, BIOS,
owner marker, registry row, active defconfig or OTA changed.
