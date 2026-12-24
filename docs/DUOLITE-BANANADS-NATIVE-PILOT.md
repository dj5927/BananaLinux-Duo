# Duo Lite: BananaDS native dual-lease qualification candidate

This is **not** an enabled NDS system, a release, or a physical-device pass.
The stock registry qualifier deliberately still withholds NDS. Buildroot
`BR2_BANANA_DUOLITE_BANANADS_NATIVE_PILOT` is default-off, permits the existing
`BR2_PACKAGE_BANANADS` only when explicitly selected for Lite, and does not
select any other emulator. A package-only build installs a pilot marker,
not a capability receipt. Do not put this package into a public image
or expose the registry until the acceptance checklist is satisfied.

Source provenance:
* GPL-3.0+ BananaDS, upstream SuperDrastic repo
  `b735f96b3acf8bfaba12004c7a7d53a3e95d5355` (source archive SHA256
  `c8abb26cacaead1f86e0680981b1301224c0841e9dd923db257e9c36e3ca4a38`).
* melonDS `906e9ebb27da8c6a715cd7abab4abfe8a8d29427` (archive SHA256
  `5edcd49fe593df24e47f29eb27636c8c4d3698dc21ac224697708a8fcd9ea262`).
* Existing RG DS patch stacks apply without fuzz. Lite-only hook follows
  the common Buildroot global patches; existing A73/no-PGO package options
  and CMake offline melonDS extraction remain. RG DS/Plus do not compile
  this adapter or receive the marker.
* No proprietary DraStic runtime, asset, ROM or BIOS included. A separate
  author grant plus qualified native engine is necessary for SuperDrastic.

Ownership: BananaUI verifies immutable Lite board and explicit package
marker. It creates one lease containing only DSI-1/upper CRTC/primary and
DP-1/lower CRTC/primary; current master and pending flip checks apply.
The parent stays alive and owns the lessor while the child owns both
leased screens and reads the game inputs. No lower BananaUI dashboard or
second overlay draws on that lease; parent does not poll the game's input.
On child exit/fork failure it closes the lessor then uses the existing fresh
UI return sequence. No single-screen fallback or direct master fallback.

Native BananaDS uses exactly the inherited MSM lease and verifies its
six-object roster and live 1080x1920 + 1280x960 connector modes, primary
types, distinct CRTCs. Upper is a pitch-aware clockwise 270-degree
rotation fitted to a centered 4:3 1080x1440 physical rectangle; lower uses
native 4:3. The 1280x960 logical canvas keeps the upstream native game/menu
layout and callbacks. The first atomic test must accept the plane scaling;
failure refuses to run rather than trying the old single-size CPU path.
Touch identities are exact built-in panel paths (4a88000.i2c top,
4c80000.i2c bottom), inverse upper rotation including black-bar rejection,
and native lower menu touch. In-game screen swapping uses display identity
rather than event number. Original keyboard/pad/menu/audio/mic source is
retained. Shader transport and companion overlay are explicitly unqualified
in this pilot; no claims of those features, and the user config is not
rewritten to claim a different shader. Real game CPU performance, dual
flip pacing and save-on-sleep still need measurement.

Existing NDS archive classification (including Korean ZIP names), save
ownership, atomic raw migration and DraStic DSV conversion stay in the
same resolver. A Lite pilot refuses non-BananaDS choices; DSi classification
still chooses BananaDS as in the original. Raw save path is
`/data/saves/nds/<game>.sav`, emulator state path is
`/data/states/nds` (do not merge DraStic state formats). No save migration
newly introduced. No raw data, proprietary application files, or ARM
objects committed.

Validation:
* Full common RG DS source patch stack + melonDS patch stack applied
  at zero fuzz. Real modified `frontend_kms.cpp` compiled to AArch64
  relocatable object with Bootlin 2025.08-1, cortex-a73, Gengis/2D/ALSA/KMS
  defines and pinned core headers. Diagnostic object SHA256
  `c218c2f0886a5696efc21fbca193b3908ab21ffcaabe76f54d7b17b81e312d29`.
  This is NOT a linked emulator binary.
* Host UI main.cpp and kms.cpp actual translation units compiled.
* Actual `Display::leaseNativeNds()` fixture with mocked libdrm tests
  exact six objects, wrong connector, lost master, in-flight flip,
  missing primary, rejected lease, and no second lease once both
  panels are owned.
* Host and static AArch64/QEMU Cortex-A72 geometry fixture tests exact
  lease roster, asymmetric rotation with padding sentinels, independent
  touch identities, inverse upper transform and black-bar rejection.
* Actual run-nds ROM-free launch fixture verifies native refusal of
  non-BananaDS, Korean ROM basename, DSi override, stock non-Lite
  BananaDS/NanoDS/SuperDrastic selection. Existing conversion source
  untouched.

Pending admission gates: package-only complete linked AArch64 binary,
dependency and license manifest (including corresponding source as
required), actual dual native KMS lease/modeset and stable 60Hz flips,
real game + screen-swap stylus + original menu save/load/quit, physical
audio/mic/controller/sleep/return, raw saves from existing device,
GPU shader/companion compatibility as separately requested, occupied
1GiB A/B root capacity and independent immutable registry receipt.
No prebuilt RG DS runtime is used; no network download at emulator startup.
