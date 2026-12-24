# Public standalone emulator source witness and package qualification

Manual on trusted main of the reviewed public source repository only. Select
one engine: BananaDS, EasyRPG, Kyuhachi, GBADS, or official PPSSPP 2.0.2
standalone SDL3. There is no RetroArch PPSSPP choice or build: the already
measured official recursive source archive's historical transport filename
is reused solely to reproduce exact upstream source bytes. LIBRETRO=OFF and
PPSSPPSDL alone is requested. No other emulator or ordinary root image target.

Two intentionally different intents:

* source-witness-only: cold fetch only the exact named upstream engine
  and direct engine source packages listed in the checked-in contract. Verify
  actual resolved Buildroot source names, exact admitted public origin,
  normal declared SHA256, actual archive SHA256 and all pinned notice files
  inside the archive without extraction or execution. For PPSSPP also verify
  official tag/tree and every 27 recursive gitlink plus archive correspondence.
  Source-only legal/provenance witness, **not a package compile or rights
  approval**. No unreviewed dependency build is started.
* package-only: requires an immutable reviewed per-engine complete source
  graph and rights/notice lock. Cold fetch the selected recursive package
  closure, verify every download SHA256 and exact package graph, review
  scoped legal-info warning-set digest, then compile offline and inspect
  locally built AArch64 ELF hashes/direct dependencies. No install/runtime,
  no QEMU or gameplay. A link pass does not establish physical device ABI,
  owner lease, menu, input, save, rotation, audio, or OTA.

The same original clean public profile generator is executed first. A fresh
separate SA output then opts in exactly one standalone package with strict
download hash enforcement, preserving the clean firmware guards and
keeping portable core selection unchanged. The private ordinary defconfig,
private runner, cached source, user data and boot image never enter this
workflow. Reviewed Git blobs are materialized without workflow or lock
metadata in an independent source directory. The existing rootfs workflow
and gate are intentionally unmodified; it remains fail-closed if another
workflow or lock arrangement has not yet been explicitly reviewed.

Source witness uses an exact cold Git source inventory receipt, not a
fabricated approval. For package builds create a genuinely reviewed lock
at tools/duolite/public-sa-locks/<engine>.json: schema
duolite-public-sa-lock-v1; scope public-source-sa-package-qualification-only;
engine and repository exact; buildroot_commit pinned 679b9ead...; package_only
true; rights_status reviewed. Include source_inventory_sha256/source_entry_count
(canonical SHA256 of the sorted path/mode/blob digest array excluding just
the explicit workflow and lock paths), workflow_sha256s (both present exact
workflow blob hashes), package_count/download_count/download_graph_sha256
(actual filtered recursive package graph, same canonical schema as rootfs),
rights_sha256 (actual human review document), and legal_warnings_sha256
(canonical sorted full WARNING: lines from .warnings and scoped legal-info
log, with package_warnings/log keys). The rights document is
docs/DUOLITE-PUBLIC-SA-RIGHTS/<engine>.json: public rights schema,
engine and scope as above, source_review and omitted_payloads_review reviewed,
source_notices actual reviewed files, and exact per-package human-reviewed
basis and obligations entries. No such approval record is generated here.
Missing/incomplete lock refuses package compilation. A rights review is
not a machine-generated legal conclusion.

Known engine source pins: GPL BananaDS from official SuperDrastic native
subdirectory plus pinned melonDS archive with exact GPL notice checks;
official Player/liblcf for EasyRPG; exact publicly released Kyuhachi
corresponding-source archive and notices; exact official gba-ds/libmgba
source and third-party notice checks; official PPSSPP v2.0.2 recursive
Git source plus SDL3 and SDL3_ttf source archives/notice pins. Full package
closure and actual runtime/license obligations remain separate. The PPSSPP
SDL3 candidate still needs inherited upper DRM lease and true 270-degree
native UI/game composition, lower UI ownership, audio and save/exit proof.

Pirry is not a choice here: prior native ARM64 link proof does not
establish this target sysroot and legacy embedded Entypo grant remains
unresolved. Separate native source/rights and ABI qualification needed.

Standard Ubuntu runner, no private cache, credentials passed to build,
source/raw binary upload, firmware, OTA or release. Only source/license
hash/ABI and bounded public failure evidence appears in standard logs.
Insufficient runner disk or isolated network capability is a real refusal;
no unsafe online compile fallback.
