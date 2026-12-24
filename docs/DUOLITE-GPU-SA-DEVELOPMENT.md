# Duo Lite native PSP + PS2 development-root source candidate

This is a separate **nonbootable owner-clean development root** profile.
Default Lite, RG DS, SM7750 and existing per-engine package qualification
are unchanged. No new public workflow/compile lock, physical admission,
runtime launch, release/OTA, redistribution, BIOS, game, proprietary DLL,
asset pack or external binary is authorized by this source candidate.

## Exact configuration and install boundary

The metadata profile explicitly selects:

- BR2_BANANA_DUOLITE_OWNER_CLEAN_ROOT=y
- BR2_BANANA_DUOLITE_GPU_SA_DEV_INSTALL=y
- BR2_PACKAGE_BANANA_PPSSPP_SA202=y
- BR2_PACKAGE_BANANA_PPSSPP_SA202_VULKAN=y
- BR2_PACKAGE_BANANA_ARMSX2=y

The normal PPSSPP/ARMS mutual exclusion is preserved outside this profile.
PPSSPP is the exact official 2.0.2 native SDL standalone source; there is
no libretro PPSSPP. GLES fallback remains compiled, X11/Wayland/direct
display WSI remains off. The ARMSX2 SDL candidate retains its existing
compiled Vulkan/native LSFG feature code and conservative unsupported
native GPU runtime gate. Its filtered source archive is generated only
by the existing reviewed exact source preparation helper. It must not
fall back to the full upstream archive.

Target install copies the actual unique source-built AArch64 ELF files
to /usr/lib/banana/gpu-sa-development/ppsspp-sa202/PPSSPPSDL and
/usr/lib/banana/gpu-sa-development/armsx2/armsx2-sdl, mode 0644. Both
contain an early runtime-denial string/guard; no launchers, game shelves
or runtime activation are installed. SDL3/SDL3_ttf versioned staged
library bytes and exact SONAME relative aliases are installed, not the
unversioned development links/headers. Static shaderc itself remains
staging-only; its four corresponding notice texts are copied. PPSSPP
extras are positive-list 41 previously witnessed text notices only,
no SDK binary or unrelated asset. All source and dynamic dependency
redistribution obligations remain separately reviewed before release.

## Verification and graph

Local exact Buildroot 679b9ead metadata-only with no package downloads
resolved both engines simultaneously, and the existing five SA plus
the two new engines. Local environment does not have system CMake;
the graph contains host-cmake 4.2.3. Standard hosted CMake may change
the graph, so repeat exact metadata on the real runner. Re-run combined
source/notice legal-info offline with force hashes and no unreviewed
warnings/errors. Previous individual PPSSPP/ARMS and five-SA receipts
are evidence only, not a combined legal or install approval. The
separate SM common legal witness covers the local host-cmake archive
and license; it does not authorize GPU SA installation.

Use gpu-sa-development-plan.py to produce canonical metadata from real
Kconfig/show-info, no private origin or mirror fallback. The new GPU
SA integrated lock, reviewed rights and actual legal receipt are
intentionally **absent**, so gpu-sa-integrated-sealed.py refuses every
unreviewed root. The eventual hosted build must use owner-clean
rootfs-squashfs only, exact reviewed rights/source gate before any
compile/install, and the existing official ARMSX2 Clang17 proof. Use
Buildroot target-finalize RPATH sanitization; the sealed verifier
compares target and packed bytes, exact AArch64 interpreter, SONAME,
all transitive providers, libvulkan.so.1 dynamic export and Turnip
ICD/driver identity. Any RPATH/RUNPATH or host/build provider is
refused. No raw binaries or images uploaded. Receipt evidence is not
runtime/device proof.

### Exact seven-SA target ELF finalization

Actual finalized packed/target bytes showed one residual empty
`DT_RUNPATH` on 17 default-path dependency libraries after the pinned
Buildroot target RPATH sanitization. Their actual built libtool/CMake
ELFs had build/sysroot RPATHs (or a CMake placeholder); staging and
target sanitization left the empty dynamic tag. The exact seven-SA
owner-clean post-build hook uses a fixed positive list of the observed
library paths and SONAMEs, validates the AArch64 regular ELF identity,
and removes only a single empty RUNPATH from a checked temporary copy
with the pinned patchelf. It checks unchanged NEEDED, SONAME, dynamic
symbols, symbol-version information and file metadata before replacing
the new build's target file. A nonempty, multiple or unexpected RPATH
is refused, and a file with no tag is unchanged. This is not a wildcard
RPATH strip or a change to the strict packed-root seal.

The Lite profile starts real eudev in init. The source-built eudev and
libudev-zero target files previously provided the same libudev.so.1
SONAME with different bytes; actual finalized consumers include versioned
LIBUDEV_183/196 imports that the zero implementation does not provide.
The exact combined seven-SA owner-clean lane retains the reviewed
libudev-zero source build and staging (the source/legal graph is not
replaced), but suppresses its conflicting **target** install. Other
models and devtmpfs-only/other development lanes are unchanged. A
separate post-build static check requires the actual eudev sole default
provider, preserved daemon/udevadm/init script, and every known actual
consumer's required versioned/default udev symbols. The independent
sealed root still must qualify its actual packed ELF closures, notice
bytes, and no-runtime/OTA marker. Source changes always require a new
exact source-lock review and fresh graph/legal/build admission.

### Owner-local reproducibility of the exact legal receipt

Buildroot's target `manifest.csv` records five repository-local or
locally generated source origins as absolute host workspace strings.
The reviewed public receipt fixed them at its real runner path. A
separate owner-local cold run can resolve the same 213 packages, 182
exact archives and all identical notice bytes yet differ only in those
five absolute path cells. `gpu-sa-seven-gate.py` now checks each of
the five named packages' exact actual origin against the actual
canonical workspace, URI scheme and expected directory suffix, then
maps only that column to the reviewed public receipt's path. The
actual source directory must resolve to the expected directory, each
of the five rows must occur exactly once, and the actual observed
rows are still logged. Host-manifest rows, all other target cells,
archive/transport/notice evidence, warning/error sets and the original
reviewed legal receipt SHA remain exact. No prefix-wide replacement,
unknown local origin, source/notice substitution, cached public compile,
lock waiver or runtime/redistribution approval is implied.

## Storage and model policy

Provision ROM folders psp and ps2 under the data root only with the
exact inert development marker. New common raw PSP folder:
saves/psp/SAVEDATA; PS2 cards: saves/ps2/memcards. Existing EasyPSP
save roots/aliases are detected by storage-plan.py and require review
before launch if different or nonempty; no migration, writes, empty
replacement or implicit symlink/mount. No PS2 memory-card format
conversion is admitted. States remain engine-version-specific:
states/psp/ppsspp-2.0.2 and states/ps2/armsx2-28dba607. User supplies
PS2 BIOS under bios/ps2; none is shipped. This profile accepts the
exact SM6125 Duo Lite board for path planning only; every runtime
launch remains denied.

Physical admission later needs independent upper-only DRM lease or
safe compositor/surfaceless presentation; upstream PPSSPP SDL window
system does not support KMS lease, SDL3 KMS Vulkan uses card-wide
VK_KHR_display enumeration, and ARMS SDL/LSFG has no native driver
qualification. Never fall back to whole card master, X11, Wayland,
or lower display ownership. Match actual Adreno driver/ICD, rotation,
touch, pad, audio, suspend/return, safe save access and model-specific
physical proof before enabling an emulator shelf. SM7750 Duo/Plus
have separate board/driver/display owner qualification and cannot
reuse the Lite marker.
