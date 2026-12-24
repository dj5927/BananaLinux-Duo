# Qt 6.12.1 isolated ARM64 SDK package QA

This is **not** a firmware option, device compositor, or emulator release. The
stock Duo Lite rootfs, firmware defaults, update paths and existing SA packages
are unaffected. No binary upload, installer, or GitHub workflow is introduced.

The two Buildroot patches recover the previous Aleksei Qt 6.12.1 recipe and
QtBase Wayland client integration. Source provenance is recorded separately;
Buildroot must be the clean 2026.02.3 checkout at
`679b9ead7620bbf193620d1ebf56f53c1764d37a`. Qt >=6.11 builds Wayland client
and scanner from QtBase rather than the legacy QtWayland package. The selected
QtBase has widgets, GUI/private, concurrent, DBus, OpenGL ES and Vulkan WSI;
Qt Multimedia uses ALSA; host Linguist and ShaderTools provide build tools.

## Local package QA

Use a dedicated Linux filesystem on the E drive, not the active firmware build
directory. Work/log/cache paths must be distinct and inside the configured local
QA root. Use a clean external repository checkout and an isolated clean exact
Buildroot checkout. The work and log paths must not exist yet. At least 40 GiB
free disk, aarch64 cross tools and qemu-user are required.

```sh
export DUO_QT6121_LOCAL_PACKAGE_QA=1
export DUO_QT6121_LOCAL_ROOT=/path/to/dedicated-E-linux-workspace
export DUO_QT6121_JOBS=2
bash tools/duolite/qt6121-common-sdk/build-qa.sh \
  /path/to/BananaLinux-Duo /path/to/pinned-buildroot \
  "$DUO_QT6121_LOCAL_ROOT/work" "$DUO_QT6121_LOCAL_ROOT/logs" \
  "$DUO_QT6121_LOCAL_ROOT/cache"
```

For metadata-only diagnostics, run `python3 prepare.py REPO CLEAN_BUILDROOT
FRESH_WORK`. The exact 116-name dependency closure and strict Buildroot hashes
are mandatory. The SDK build separately verifies the CMake selection,
cross-wrapper and actual ARM ELF/QEMU tool contract, then the four official
Qt source tarballs and their package-recorded license file hashes. No legacy
QtWayland compositor is built; Weston is a headless QA dependency only.
Actual ARM Qt client compilation is required for the package success marker.

The previous ARM64 QEMU Weston test did reach a configured XDG surface, load
the real libqwayland platform plugin and attach/commit a buffer. Its final
verifier matched the log backwards. `verify-widget-log.py` checks the actual
path-first plugin load, configure, attach and commit plus the exact client marker.
This package-only entrypoint intentionally does not mount/chroot or run Weston.
A fresh isolated runtime execution and stronger compositor readback remain
separate from the package build.

## Legacy Qt frontend ABI fixture
The package build also configures a tiny independent CMake client mirroring the
legacy frontend at bfa792ddbff11c102521124f235ccb310cac6e6a: Core, Gui, Widgets,
Network, LinguistTools, Qt6Gui_PRIVATE_INCLUDE_DIRS, the Qt 6 QPA native
interface and qt6_add_translation. Qt6LinguistTools_DIR explicitly selects the
matched host package. The imported lrelease must be an x86-64 6.12.1 tool; the
client must be AArch64 and link the four Qt shared modules. A synthetic Korean
TS is compiled and loaded by the ARM client via QEMU. There is no software
or device launch, no network request, no upstream translation copied here.
Qt 6.12's official module config no longer implicitly loads private counterparts
for ordinary Gui consumers. This fixture explicitly sets
`QT_FIND_PRIVATE_MODULES=ON` only for the legacy consumer, verifies the actual
GuiPrivate target and old private include variable/header, and diagnoses
missing host Linguist target/macro separately. The public run 51537004273
proved the independent ARM64 Qt/Wayland SDK and widget link before its old
legacy CMake guard refused. This compatibility correction requires a fresh
actual legacy link/QEMU result when a Qt app needs it; not yet a pass.
A failure indicates SDK/API incompatibility requiring review, not permission to
fall back to system Qt or to patch the legacy frontend blindly.

## Public isolated hosted witness
The separate manually dispatched public workflow records the actual Ubuntu
runner capacity (at least 40 GiB free; no SDK removal) and exact Qt package
metadata. The metadata-only intent downloads no package archives. The
legal-witness-only intent is unavailable until the full observed source graph,
declared archive SHA256 hashes, origins and recipe inventory are reviewed and an
exact `public-graph-lock.json` is committed in a separate reviewed change.
It cold-fetches only that graph, checks the actual archived bytes and Qt
license files, runs Buildroot legal-info offline and records notice identities.
Only public metadata JSON is uploaded, never archives, SDK binaries, firmware,
or notice/source text files. The first two intents never compile packages or
approve distribution. The third intent, compile-link-only, requires separate
review of the actual successful legal witness and an exact public compile lock.
Every archive is rehashed and the complete legal receipt, notices, manifest
rows, warnings and Qt source-license receipt must match it. SDK packages are
then compiled into disposable target staging without network access. Only
compile-receipt JSON is exported; no device image, installer or SDK archive.
The smoke client links ARM64 Qt/Wayland; the synthetic Korean .qm test uses
QEMU without a compositor or network connection. No physical claims or OTA
permission follow from any diagnostic. A local build remains independent.

## Rights, device qualification and release

The source/notice receipt checks exact official selected archives and
Buildroot's recorded package license texts. It is **not** a distribution
authorization or a full dependency corresponding-source audit. Qt LGPL/GPL
requirements, exceptions, third-party notices and applicable relinking/source
obligations must be satisfied for every distributed component; preserve original
copyright and license notices. No source archives or compiled libraries are
added to this repository. Physical DRM, GPU, dual-panel lease/return, rotation,
touch, audio and suspend on all three models remain unverified. No constrained
DuckStation product is included. Do not use this diagnostic success to enable
Qt in firmware, SA launches or OTA.
