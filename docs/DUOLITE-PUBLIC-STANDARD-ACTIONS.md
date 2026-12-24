# Standard public Actions: incomplete owner-clean root only

This workflow belongs **only** in a newly reviewed, separate public source
repository, not in a private repository or a fork. It is manual on trusted main,
uses the standard Ubuntu runner and **does not** upload any artifact, source
archive, root filesystem, kernel, firmware, cache, legal bundle or OTA. No
private Git references, credentials, caches or run receipts are needed. It
preserves the existing public owner-clean generator (including its ban on
workflow and OTA directories in the materialized build input).

The current source candidate is deliberately **not ready to build by this
workflow**: its source hash and rights closure remain incomplete and its
public seed disables enforced download hashes. No lock or rights approval
is supplied. A future reviewed patch must change the actual public seed to
BR2_DOWNLOAD_FORCE_CHECK_HASHES=y, update the omission manifest's exact seed
digest, and verify the actual resolved owner-clean configuration. Do not
override the generator or force option from a workflow command line.

Required checked-in lock: tools/duolite/public-build-lock.json
(schema duolite-public-build-lock-v2). It must contain:

- scope: public-source-and-owner-clean-rootfs-build-only
- repository: exact new public owner/repository
- buildroot_commit: 679b9ead7620bbf193620d1ebf56f53c1764d37a
- source_inventory_sha256 and source_entry_count: canonical JSON array of
  [path, Git mode, SHA256(blob bytes)] for every Git blob sorted by path except
  the lock itself and every exact listed public workflow; includes the rights document
  and all materialized source/notice inputs. Canonical JSON is UTF-8,
  sorted keys, compact separators and ASCII escapes. No changes without review.
- workflow_sha256: exact map of workflow path to SHA256 of its Git blob. The rootfs path is mandatory; the only additional allowed path is .github/workflows/duolite-public-sa.yml, if separately reviewed and present. Both are excluded from materialized rootfs build input. Any unnamed workflow, omitted expected workflow or hash mismatch fails closed.
- download_graph_sha256, package_count, download_count: canonical graph of
  actual resolved Buildroot show-info (normalized local sources; exact external
  URI lists (including the two exact reviewed repository-local source archives: Kairo98 (repo-file:system/kairo98) and non-audio Ozone/XMB UI subset (repo-file:system/retroarch-assets), verified by immutable SHA256 before and after staging), source SHA256 declarations, package versions, licenses, license
  files, redistributable flags and dependencies), using the gate's exact schema.
  Download count counts distinct remote download directory/file keys. Local
  UI/daemon input is covered by immutable Git inventory, not a remote archive.
- rights_sha256 and rights_status: reviewed, with exact immutable SHA256 of
  docs/DUOLITE-PUBLIC-SOURCE-RIGHTS.json. Required document schema
  duolite-public-rights-v1; scope identical; source_review and
  omitted_payloads_review must both be reviewed; source_notices must list
  reviewed in-tree notice files. The packages object must cover every
  resolved package by name, with status reviewed, an actual basis and
  obligations explanation for each (including metadata-only entries).
- legal_warnings_sha256: SHA256 of canonical JSON with readme/log keys,
  each value the sorted full WARNING: lines (including repeated lines) of
  actual legal-info README and log from independently reviewed source.
  Any technical limitations must be explicitly covered by the rights record.
- rootfs_only: true

These fields are a human-reviewed provenance and rights record, not an
automated legal opinion. Before approving a lock, review every source/asset,
license, corresponding-source and notice obligation. Do not manufacture
review status merely to pass CI. Any changed tree, source plan, license or
workflow requires an updated review; package graph and all external archives
are checked again on a cold runner. The actual legal-info output also needs
independent human review; successful generation alone does not confer
redistribution rights. The workflow additionally refuses any legal-info warning set that differs
from the independently reviewed exact set; common technical limitations are
not silently waived.

Only rootfs-squashfs is built, offline after exact cold downloads. A standard
runner may refuse insufficient disk or namespace isolation (80 GiB is a
conservative cold-build capacity, not a measured requirement or a claim that
a free runner provides it). There is no unsafe fallback to a cached or online
compile. Kernel components can arise as dependencies, but are never staged
for publication. Only an incomplete-root marker and compressed firmware
absence are checked; no byte of the result is uploaded.

The current reviewed source seed asks for 14 candidate cores, including a separate source-only Kairo98 repack. It is not the private development firmware and cannot reproduce that image as-is. Final source-rights, generator, download and build locks remain pending. Neither a successful
cold compile nor a public Actions result proves boot, hardware, save migration,
display, input, sound, or any authorization for OTA.

The Ozone subset is an explicit separate source graph change, not the original full media archive. It excludes all audio/BGM and obsolete source Spoqa fallback (the existing exact Nanum Gothic install supplies the same target path). Selected visual assets preserve upstream bytes and font-specific notices. The final rights and legal-info review remain pending.

## Metadata-only runner witness

Manual owner-clean-source-metadata is independent of the locked rootfs job. It stages only the exact public Git source, excludes workflow/OTA and rootfs lock files, clones pinned Buildroot, resolves the real Ubuntu graph with explicit apt cmake and checks the actual BR2_HOST_CMAKE_AT_LEAST requirement. The witness emits canonical package metadata and graph hash to the Actions log; it downloads no package archives, runs no legal-info or rootfs build, creates no lock and uploads no artifact. owner-clean-rootfs-only remains locked and now checks the same exact CMake prerequisite before graph validation. Metadata agreement is not a rights or build approval.

Legal-info exit status alone is insufficient: Buildroot can report ERROR diagnostics for missing license hashes and continue. The locked rootfs gate refuses every ERROR: line in the report or log before comparing the exact reviewed WARNING set. Resolve source/license hashes rather than waive such errors.


### Optional public source-only legal witness

The manual `owner-clean-legal-witness` intent also requires `legal_source_head` equal to the exact reviewed public main checkout SHA. It uses the same metadata stage and refuses before package download unless the canonical previously observed public rootfs graph is exactly 186 packages, 153 unique source archives and SHA-256 `e35500a906f8603d09e1e43c6db71a7a5324fb8cb100f4dd0fa8e292d19fde78`. This graph pins all URI and SHA records, including the selected non-audio RetroArch assets; no alternative full archive is permitted. The fresh download directory is empty, forced checks are enabled, and all 153 actual source archive bytes are rehashed. It then runs only Buildroot `legal-info` using an unprivileged, network-isolated namespace and reports manifest rows, notice file hashes, warning/error sets and actual exit status. It does not compile/install packages, build an image, publish an artifact, grant redistribution rights, or create/change the reviewed rootfs build lock. Unknown graph changes require a separately reviewed graph update; errors fail even if Buildroot exits zero. Warnings are evidence for review, not approval.

The public owner-clean wrapper explicitly forces `BR2_DOWNLOAD_FORCE_CHECK_HASHES=y` in its generated profile and refuses a resolved configuration without that setting. The original reviewed seed and its source-manifest hash remain unchanged; the exact canonical package/archive graph is checked independently before legal witness/download. The legal witness prints the runner capacity and explicit preflight refusal reason.

The pinned Ozone non-audio source subset uses an explicit Buildroot `file+file://` extra-download URI so the real download wrapper selects the local file/cp backend, not wget. The gate permits only that exact local directory and archive SHA; canonical `repo-file:` graph identity remains unchanged. The original full media archive remains excluded.

The exact separately reviewed Qt source/metadata/legal-witness workflow is the only additional workflow path permitted by this gate: `.github/workflows/duolite-public-qt.yml` (SHA-256 `fd572be24bed035a2330a5117f0d94a78c7eb06e231153f60eca3dcb0874cf43`). A rootfs lock must still bind every present workflow by exact SHA; an altered Qt workflow requires its own explicit review. Linux 7.3.5 COPYING, syscall exception and GPL-2.0 notice hashes are pinned from the exact verified archive/extracted source; local banana-ui refers to the exact repository MIT LICENSE hash. These are notice/source identity checks only, not redistribution approval.

The latest exact notice-metadata change makes the local banana-ui MIT notice self-contained, and records bananad MIT plus the explicitly GPL-2.0-or-later sleep-tree.h with both package-local notices. The canonical graph changes only those local license descriptors/paths; every one of the 153 existing archive keys and SHA-256 values is identical. The 25 remaining previously missing external-package notice hashes were taken from exact verified primary source archives, with declared patch-file paths reviewed for notice changes. Actual fresh Kconfig resolves 354 declared license-file records with hash declarations for every one; the cold offline legal-info run remains the postpatch byte/technical warning check. No binary release or redistribution rights are implied.

The curated GLSL shader package is a separate exact 15-source/15-new-preset local repack from upstream commit ce9a41242e27f41e16bc35c28943466cee3e8ff8. The full upstream collection is excluded (upstream issue #128 still asks about files without explicit license: https://github.com/libretro/glsl-shaders/issues/128). The repack contains no images/textures/media and no copied upstream presets, preserves individual shader GPL-2.0+, MIT and public-domain headers and exact license texts, and retains the three normal launcher preset names. Buildroot installs only the explicit categories and notice files; every embedded source license file is declared with an exact hash. This source review does not grant rights for the excluded full collection or for complete firmware distribution.

The actual forced-hash curated graph has 186 packages/153 archives; only the GLSL shader package changes, 152 other archive SHA records unchanged, 373 declared license files all hashed. Exact targeted Buildroot local shader legal-info checked all 19 notices and the source archive. A host GLES 100 compile/link fixture using 15 selected shader target copies found six failures with the former vertex-only precision rewrite and all 15 link with symmetric COMPAT_PRECISION highp normalization. Every preset target resolves and the three launcher preset paths are retained. This is a host llvmpipe test, not physical Adreno or RetroArch runtime verification. The new full source graph still requires its actual public legal witness and reviewed compile-only lock before rootfs compilation.

The new local LCD preset uses linear filtering for zfast-lcd and viewport scaling for lcd3x, preserving their intended source-compatible settings. All upstream shader code and target precision normalization remain unchanged by this preset correction.
