# Qt 6.12.1 common ARM64 runtime candidate

The user requested Qt6 libraries in both private owner test image families.
The previously sealed Lite and SM7750 targets had `BR2_PACKAGE_QT6` unset.
Their current standalone emulator candidates mostly use SDL/native KMS, not
Qt. The new distinct profile explicitly requests a future Qt client runtime;
it does not switch those frontends, run a compositor or enable display/OTA.

## Actual source/config lane

Start from a new canonical native Linux workspace with enough free disk and
memory, independent exact public-source build tree and read-only preserved
resolved `.config` of the corresponding owner-clean Lite or SM common target.
The original target, toolchain and package recipes must remain untouched.
The two SM models can share the common ARM64 Qt userspace, but board-specific
graphics/lease admission stays separate. Do not swap Lite and SM binaries.

Apply the existing Qt 6.12.1 backport and QtBase client/scanner patch to a
fresh Buildroot 2026.02.3 (`679b9ead7620bbf193620d1ebf56f53c1764d37a`) checkout,
then apply `buildroot-runtime-wayland.patch` and
`buildroot-wayland-runtime-125-149.patch` in that order. The latter fixes the
actual Mesa 26.3.1 Wayland configure requirement of protocols >=1.49, whose
official release requires scanner 1.25. It conditionally selects only the
exact upstream Wayland 1.25.0 (host+target) and protocols 1.49 in this new
runtime profile; all existing non-runtime/QA profiles retain their old
versions. Official GitLab archives and published SHA256/SHA512 are
independently checked, with both actual COPYING files byte-identical to the
prior reviewed source versions. No fallback download or relaxed requirement.
This creates a
runtime-only explicit option separate from the QA profile. `profile.py`
generates a fresh config retaining all selected previous core and SA symbols.
For Lite use the exact owner-clean seven-SA config; for SM use the exact
common candidate config, not a Lite config or a firmware carrier. It requests
QtBase Core, GUI, Widgets, Network, Concurrent, DBus, OpenGL ES, Vulkan WSI,
QtBase Wayland client, fontconfig, PNG/JPEG, ALSA Multimedia and ShaderTools,
XKB data and Wayland protocols. It forbids Weston, old QtWayland, QA flag,
XCB/EGLFS/linuxfb backends, target Linguist/SDK tools and extra multimedia
backends. QtBase defaults to `wayland`; missing compositor is a refusal, not
permission to take the display or reach internal storage. The custom Mesa
recipe selects Wayland EGL/WSI **only when this runtime profile is selected**,
retaining the original desktop X11 choice and direct DRM/GBM functionality.

The following metadata-only procedure is in a fresh output tree. It must
never be treated as a build permit:

```sh
# Paths here must refer to genuinely distinct canonical local directories.
git -C "$BR" apply "$SRC/tools/duolite/qt6121-common-sdk/buildroot-qt6121.patch"
git -C "$BR" apply "$SRC/tools/duolite/qt6121-common-sdk/buildroot-qtbase-wayland.patch"
git -C "$BR" apply "$SRC/tools/duolite/qt6121-common-runtime/buildroot-runtime-wayland.patch"
git -C "$BR" apply "$SRC/tools/duolite/qt6121-common-runtime/buildroot-wayland-runtime-125-149.patch"
python3 -B "$SRC/tools/duolite/qt6121-common-runtime/wayland-backport-source.py" \
  --current-cache "$ACTUAL_UPSTREAM_WAYLAND_CACHE" --prior-cache "$PREVIOUS_REVIEWED_CACHE" \
  --output "$OUT/runtime-wayland-backport.json"
python3 -B "$SRC/tools/duolite/qt6121-common-runtime/profile.py" \
  --model "$MODEL" --base "$PRESERVED_CONFIG" --generate "$OUT/.config"
make -C "$BR" O="$OUT" BR2_EXTERNAL="$SRC/buildroot" olddefconfig
python3 -B "$SRC/tools/duolite/qt6121-common-runtime/observe-graph.py" \
  --model "$MODEL" --br "$BR" --out "$OUT" --external "$SRC/buildroot" \
  --base-config "$PRESERVED_CONFIG" --baseline-show-info "$PRESERVED_SHOW_INFO" \
  --prior-isolated-qt-metadata "$QT_METADATA_RECEIPT" \
  --wayland-backport-receipt "$OUT/runtime-wayland-backport.json"
```

The actual metadata must show the pinned Qt sources, selected client scanner,
`QT_QPA_DEFAULT_PLATFORM=wayland`, Adreno Mesa `x11,wayland` when the desktop
profile is selected, and Wayland Vulkan WSI. Compare all changed existing
dependencies as well as new packages. The previous isolated SDK legal receipt
is useful identity evidence for matching source archives only, not permission
to reuse a different combined graph. Review the actual source/recipe inventory,
strict declared archive hashes and HTTPS transport, run a fresh offline actual
legal-info witness for the Qt runtime closure under each combined config,
preserve all notices, and require an independent review before compile.
No old public build lock or old seven-SA legal receipt admits this profile.

`runtime-source-plan.py plan` bounds the named Qt/Mesa/Vulkan/XKB runtime
closure (also FFmpeg in the existing Lite SA profile, since its optional XML
dependency changes). It compares all declared archives with actual prior
base and isolated Qt legal/byte receipts. The two exact new Wayland archives
are admitted to the source plan only via the separately verified actual
`--wayland-backport-receipt "$OUT/runtime-wayland-backport.json"`; every
other archive must still match the existing base/Qt receipts. Its new host
and target Wayland and protocols COPYING bytes must be checked against that
receipt in the real legal-info. `seed` copies only matching ordinary
download archives into a new private cache, never binaries; `--fill-missing`
may fill another private cache after checking every already present archive.
Fetch only its listed missing `*-source` targets directly with strict hashes,
no backup mirrors. `verify` rehashes the complete named archive closure.
Use `run-legal-info.sh` in a separate unprivileged network namespace to run
genuine named Buildroot legal-info after rechecking these bytes. Then run
`runtime-legal-audit.py` against the actual manifest, notice paths, warnings,
log, exit status and prior exact Qt notice hashes. Review that output rather
than treating the evidence as permission to distribute or compile.

Named runtime targets can compile the actual Qt, Mesa and WSI closure in a
separate output after source/rights review, with bounded parallelism and no
network access during compilation. Do not relabel old prebuilt libraries,
reuse another board's SDK, mix userspace from unrelated builds, or add host
tools to final images. A fresh full combined target is preferred. A private
composition must independently prove exact ABI/package/source provenance,
every changed provider (including Mesa, Vulkan, and affected shared libs),
immutable root inventory and recursive closure before replacing a file.
`run-package-compile.py` accepts the SHA256 of an independently reviewed
actual legal audit, rechecks exact config, graph, package archives and notice
bytes, requires a separate unprivileged offline namespace and two explicitly
allocated CPUs, and starts only the named package targets. It checks at least
5 GiB available memory and 40 GiB free disk before and during compilation;
low resources stop this process group only. It leaves a real log/exit status
and never finalizes or assembles a device image.

## Validation and actual device obligations

```sh
python3 -B tools/duolite/qt6121-common-runtime/test-profile.py -v
python3 -B tools/duolite/qt6121-common-runtime/test-audit-target.py -v
python3 -B tools/duolite/qt6121-common-runtime/test-runtime-source-plan.py -v
python3 -B tools/duolite/qt6121-common-runtime/test-wayland-backport-source.py -v
python3 -B tools/duolite/qt6121-common-runtime/audit-target.py "$FINAL_TARGET"
```

The last command checks real finalized target AArch64 shared objects, versioned
Qt SONAME/filenames, required Wayland QPA plugin, selected runtime plugins, matching XKB
files, recursive ELF dependencies within the same target, no host build tools,
and no build RPATH. It deliberately does not prove physical runtime or legal
admission. Current target builds must still show actual legacy Qt CMake ABI
compile/link/QEMU receipt if that path is used, and a known-good lease-aware,
model-specific compositor/display lifecycle before any graphical Qt SA can run.
Qt libraries alone do not turn an SDL VulkanDirect PS2 renderer into a visible
leased output. Do not enable Qt apps merely by including these libraries.

The separate actual private runtime projection keeps only the exact Wayland
platform plugin under Qt's `platforms/`. The observed Qt 6.12.1 raw target
configuration can build VNC, Vulkan display, minimal/offscreen and other
Qt QPA platforms as siblings; they are **not** part of this fixed private
Wayland display route. `inventory-runtime.py` records the actual excluded
platform leaves and resolved bytes/SHA/alias/reason without admitting
them or their unnecessary closure. Required Wayland client integrations,
image formats, styles, audio/multimedia and actual recursive providers remain
subject to the ordinary exact inventory. `audit-projection-abi.py` rechecks
the exclusion identities against the actual named output;
`audit-target.py` refuses every non-Wayland QPA in the final projected root.
This is a projection-only refinement, not a change or rebuild of the
independently reviewed native compile graph.

The named Qt package install is not Buildroot target-finalization. The
actual Qt 6.12.1 base target has stock RUNPATH `$ORIGIN` on runtime libraries
and `$ORIGIN/../../../` on Wayland/platform plugins, while some raw
autotools providers retain build-host RPATH. The final Qt target audit
still requires zero RPATH/RUNPATH. Use the separate
`finalize-reviewed-rpath.py` only after the matching actual full named
runtime exits 0 and the actual selected inventory and complete ABI audit
are reviewed. It accepts a model-specific independent JSON review:

- scope `reviewed private exact Qt runtime RPATH finalization only`;
  exact model, physical/distribution false; exact inventory, ABI, runtime
  legal and own-model prior host-build receipt SHA values.
- patchelf evidence: exact old own-model build path, same model, actual
  host tool SHA/version, legal host manifest SHA and pinned official
  patchelf 0.13 source/COPYING SHA. No host PATH fallback.
- files: explicit chosen relative ELF paths, each exact actual inventory
  regular-file row and observed raw RPATH list. Never a protected
  libc/loader/toolchain or preserved reference provider, forbidden QPA,
  unreviewed ELF, unrelated runtime, symlink or Weston stock path.

Run in a fresh output directory outside both actual source builds, with
the ordinary existing two-CPU unprivileged offline resource guard. It
creates only per-file copies, twice independently invokes the exact
reviewed patchelf `--remove-rpath`, requires deterministic bytes and
unchanged ELF headers/section layout/size, every byte outside the original
RPATH string ranges and dynamic table, all non-RPATH dynamic entries,
dynamic imported/exported symbols and GNU versions, relocations, notes,
SONAME/NEEDED/permissions. It rehashes the original leaves and records exact
before/after identities. No blanket strip, alias rewrite, root install or
public/runtime/physical admission. The independently reviewed final root
composer must select only those exact finalized copies where required and
must still prove final target no-RPATH and recursive ELF closure. The
separate fixed Weston upstream runtime RPATH exceptions do not use this
Qt finalizer.

The two host-only synthetic tests exercise contained/uncontained paths and
real native synthetic ELF removal against each model's actual old host
patchelf; no actual target library is modified or executed.

Private local test artifacts only while distribution, device and rollback gates
remain incomplete. Preserve Qt LGPL/GPL notices and relinking/corresponding
source obligations. Never upload owner firmware or source/binary artifacts
from this diagnostic. No change to old public Qt SDK workflow or artifact.
