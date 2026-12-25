# SM7750 shared SA source and native transport requirements

This is a distinct **SM7750 Cortex-A53 source/legal/named-compile witness**.
It does not admit a bootable target, native SA launch, firmware, rootfs,
persistent data, OTA, public redistribution or any physical model. The
previous fourteen-core SM common gate, existing owner-local shared core
prototype and Lite source/owner-test paths retain their independent scopes.

## Exact model separation

The two retail SM7750 models use the pinned Armada-derived model profiles
(Armada commit `ace4239ce689e4dc24eea1dca7f45684eb9e9702`); the owner has a
physical Duo, not a physical Duo Lite Plus. An OpenABL device selection plus
exact FDT is selection consistency, **not** independent physical identity.

| Profile | Top | Bottom | Reference input | Refresh |
| --- | --- | --- | --- | --- |
| retroid-duo | DSI-1, 1080x1920 native, 270° -> 1920x1080 logical, i2c8 focaltech,ft5452 | DSI-2, 1280x960, 0°, i2c6 focaltech,ft5452 | controller source reference 2022:3001; actual analog/digital behavior independently tested | 60/120 Hz |
| retroid-duo-lite-plus | DSI-1, same geometry, i2c8 himax,hx83112a | DSI-2, same geometry, i2c6 focaltech,ft5452 | same reference is not model ID; independently test physical direction/touch/trigger mapping | 60 Hz only |

Never fall back to Lite DP-1, a generic RGDS connector, a full DRM card master,
another model DTB or a user-supplied board/geometry override. Validate each
physical CRTC/plane/format/pitch, independent top/bottom leases, real input
enumeration and transformed touch, display flip acknowledgement, focus,
audio ownership, save transaction and return to menu. A 120-Hz Duo mode
must not be selected for Lite Plus. Use exact model/profile + runtime
authorization plus actual physical tests; a successful A53 compile is not
runtime or performance proof.

## Separate SA routes and source-only build scope

- PPSSPP 2.0.2 / ARMSX2: reviewed SDL3 source providers and Vulkan link
  witness only. Actual inherited top lease, independent lower menu,
  orientation, present/recovery and audio/input handoff not yet qualified.
  ARMSX2 must retain pinned Clang17 preserve_most and exact filtered source;
  no foreign donor DLL/BIOS/assets.
- BananaDS, GBADS: dual-panel native source compilation only. Their
  eventual native adapter must bind both exact model display/touch paths,
  save format, independent bottom UI and exact lifecycle; the existing
  Lite adapter is not an SM model receipt. No RGDS binary or generic
  KMS path is installed by this SM witness. SuperDrastic is the MIT
  **source-only companion** witness; proprietary DraStic is not selected
  or supplied, nor does the companion imply a usable engine.
- EasyRPG, Kyuhachi, legacy DuckStation, Pirry Saturn: source-built A53
  witnesses only; new explicit private top lease adapters, input, audio
  and return to menu still require review. Existing Lite owner-entry
  denial never admits an SM launch. No SA installer is enabled here.
- FBNeo: pinned noncommercial source/core link only, no ROM content,
  high-score payload install, launch or blanket redistribution grant.
  Flycast 2021 offline is a **libretro core** witness, not proof of a
  standalone Dreamcast engine or modem/arcade runtime.
- Qt6.12.1 common runtime/source/legal/ABI proof is a separate named lane.
  These lanes eventually require a reviewed combined A53 graph and the
  exact per-model hardware adapter receipts before image composition.

`banana_retroid_sm7750_sa_source_witness_defconfig` keeps the existing
board-neutral, firmware-free 14-core base, explicitly selects the named
additional core/SA source packages, and leaves all target installs for
those executables off. Source and legal goals require a separately
reviewed exact metadata graph lock; named compile requires a separate
actual legal/rights permit and bounded two jobs. No ordinary source,
legal-info, package-install, target-finalize, filesystem, kernel, image
or deployment goals are allowed in this scope.

Use the existing public-source pins and independent license/notice
hashes; no A73 binaries or private firmware from Lite, no protected
ROM/BIOS/media, no proprietary engine extraction as a substitute. FBNeo
noncommercial and Pirry supplied-binary EULA/source distinctions remain
specific rights constraints. All public distribution, runtime admission,
persistent A/B and OTA remain independently gated.

## SM-specific deterministic positive text source (Pirry)

The original exact upstream Pirry archive may carry excluded media/assets and
is not required by this SM-only lane. Preserve the separate legacy/Lite pin
and extraction route unchanged. The locally reproducible **929 positive text
source files** from official upstream commit 4b7b7721ad9de6039281390762372f364a1f30a6
are checked against the existing exact source lock; no whole archive, ROM,
BIOS, music/test media, supplied platform binary, embedded font/graphics,
or donor executable is fetched or staged. The source-only USTAR is sorted,
mode0644, uid/gid/mtime0, 20,162,560 bytes, SHA256
bc20a68101afe4f4aae1fbbcf25d89cd13383c9900edec00837b92e43d89642b.
Use the positive existing local source tree and `rebuild-pirry-selected.py`
to populate a new isolated cache only after exact review. It never downloads.
The second 275-text-file libchdr archive is independently pinned (SHA256
2ce7b81b06cdefa1b7eb1aa3f411fc1e2adfc80c55c70cd2da9cdc7f38675436)
and cannot be replaced with a whole libchdr archive containing test audio.

The new plan/lock schema v2 binds these source-only inputs. Original source
plan remains separate and the new hard-null lock admits no build by default.
Pirry source GPL and mixed notices/EULA are preserved; no agreement to
supplied-binary EULA, no public redistribution, no runtime admission.

## Source identity and private approval v3

Buildroot Kconfig writes the external source Git version into the raw
`.config` during syncconfig. Updating a tracked approval lock commit would
therefore change the exact configuration even when every selector is the
same. Do not normalize or ignore that raw difference. Keep the tracked
source lock permanently hard-null and the source checkout clean. A reviewed
local-only source authorization is a fixed ordinary one-link owner-only
mode0400 file `sm7750-sa-local-source-lock.json` alongside the exact plan
in the isolated output. No Make/environment path override is admitted.
It binds the exact current Git commit/tree, raw config, canonical graph,
archive map, both derived source pins, and the actual private source
staging receipt `v3-all-existing-source-staging-receipt.json` at the fixed
work root. Every archive is rehashed before source/legal/compile. The
separate actual legal result and independent compile permit remain required;
the latter is also ordinary owner-only read-only and local only. Never
commit private approval receipts or publish them. All default/no-private-lock
builds remain refused. No runtime, firmware, image or OTA is admitted.
