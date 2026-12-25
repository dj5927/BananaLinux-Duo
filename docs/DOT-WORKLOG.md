# BananaOS Duo family — development handoff / work log

This branch is documentation-only. Build from **main** and pin its exact commit; never build from `dot/worklog`. Each recorded successful source/compile check is scoped to its exact source, configuration and test. Development-only receipts are not boot, emulator runtime, redistribution or OTA activation evidence. The source/donor and board/owner rights gates remain in force. Do not edit earlier reports to claim success retroactively; append the next dated checkpoint with the exact source/build outcomes and remaining conditions.

## 2026-12-25 KST — overnight development

### Source timeline (verified public main)

| Commit | Change |
| --- | --- |
| `c1eaf22e1aa4c5c2f98a2e269abb8a9a0cd2f6a9` | Inherited seven-SA source baseline. |
| `df82f1f642e7dfb42c16bc89cee8289f75b90679` | Correct NGP/WonderSwan exact license installation on both Duo family paths; admit missing exact zlib/libchdr text inputs for Saturn. |
| `3607381f824eb18ec0b32e483d5fba011e2d9600` | Recognize exact generated Mesa Cortex-A73 ICD; current-project Lite OTA feed/model/checksum/preflight support. |
| `d8644a8cd6908faec62b049360c3ac474c1bc8e3` | Admit exact declaration-only VDP2 interface; distinct seven-SA private composition route; offline SM7750 persistent SD / boot-count admission predicates. Source inventory locks refreshed after review, no runtime admission changes. |

### 04:10 KST checkpoint

- Lite: [seven-SA integrated owner-clean CI on 3607381](https://github.com/dj5927/BananaLinux-Duo/actions/runs/51641623777) in progress. New exact local native build on d8644a8 launched; pinned Buildroot/source admission, 9 signed LLVM17 packages, 213-package/182-archive graph, exact ARMSX2 source selection verified; cold archive acquisition ongoing. Owner-local seven-SA composer tests passed; actual fresh root and boot component build not yet finished.
- SM7750: [common target-finalize CI on df82f1f](https://github.com/dj5927/BananaLinux-Duo/actions/runs/51640641773) in progress; exact notice installation correction and regression fixtures passed. Local separately pinned kernel build has both model DTBs verified and real Image/modules still compiling. New exact owner-clean local target-finalize run on d8644a8 preparing. Model-specific data, boot, owner inputs and A/B admission remain independent gates. No final persistent SM7750 image.
- Saturn: [legal witness on d8644a8](https://github.com/dj5927/BananaLinux-Duo/actions/runs/51647674579) PASS, [exact hosted ARM64 compile](https://github.com/dj5927/BananaLinux-Duo/actions/runs/51648505178) in progress. Prior zlib and VDP2 failures corrected; independent ARM64 auxiliary full compile + executable metadata verification PASS. Package remains compile-only, not an admitted runtime.
- Flycast: [exact compile witness on c1eaf22](https://github.com/dj5927/BananaLinux-Duo/actions/runs/51622043661) PASS; source/runtime release admission not inferred.
- OTA: Lite current public feed parser, 11 new + 18 existing offline fixtures passed. SM two distinct model IDs and offline storage/counter tests passed; current single-root carrier is not automatically A/B. No image, OTA, or distribution authorization asserted by synthetic tests.
- Local build capacity established on a separate native Ubuntu 24.04 WSL workspace; prior work/builds preserved. No private assets, binary payloads, credentials, private logs, physical device data or owner firmware copied to this public worklog.
- Finish state: **0/2 current final owner-local SD images**. Local builds, actual root/static seals, model-specific boot/firmware inputs and independent composition receipts still required; physical device and OTA activation qualification remain separate. Keep the prior builds running; do not duplicate by restarting them solely because main advances.

### 04:11 KST update

- Exact SM7750 d8644a8 local controller launched on separate native ext4 work directory. Initial reviewed public source staging produced its exact build-scope receipt; offline legal and common target-finalize remain pending. Both Lite and SM local builds now have independent work directories, process/resource guards and private output plans. No public binary release.

## 2026-12-25 04:20 KST — build checkpoint

- Source baseline: `d8644a8cd6908faec62b049360c3ac474c1bc8e3` (main); no new source patch admitted in this interval.
- Lite: [public qualification run 51641623777](https://github.com/dj5927/BananaLinux-Duo/actions/runs/51641623777) in progress. Exact owner-local full build is acquiring hash-checked source archives; isolated composer tools passed five synthetic tests. Neither qualification nor a complete SD image is claimed yet.
- Duo Plus: [common compile run 51640641773](https://github.com/dj5927/BananaLinux-Duo/actions/runs/51640641773) completed with an unexpected ICD filename audit refusal after target-finalize; previous notice-family refusal cleared. Exact filename and minimal correction are under investigation. Separate clean local source acquisition initially hit GNU Make 4.3 stack failure, then resumed actual verified downloads with 64 MiB soft stack and unchanged source/rights gates. Exact kernel image exists; module compilation/receipt still pending.
- Saturn: [legal witness 51647674579](https://github.com/dj5927/BananaLinux-Duo/actions/runs/51647674579) passed; [compile witness 51648505178](https://github.com/dj5927/BananaLinux-Duo/actions/runs/51648505178) in progress. Earlier independent ARM64 compile witness is not a runtime qualification.
- Final independently verified Lite / Plus SD images: **0/2**. Owner-firmware, physical-board and OTA activation gates remain fail-closed. No incomplete firmware or OTA activation published.

## 2026-12-25 04:24 KST — SM Turnip compile audit correction

- Pinned Mesa 26.3.1 per-architecture manifest naming follows Meson `host_machine.cpu()`; the reviewed SM7750 common defconfig/cross file selects Cortex-A53, while Lite selects Cortex-A73.
- Main contains explicit SM-only manifest profile in `d68beda400edd4bb428fa770a7aacfa960539877`. Legacy reviewed Lite acceptance is unchanged. Cross-profile, duplicate, malformed, symlink and invalid marker cases are refused. Root repeated the synthetic parser, 9 SM audit tests and 4 sealed GPU tests successfully.
- GPU and SM exact source inventory locks were rebound without changing rights, workflows or graph. [Current main 37a66112e29decd7dadc1b77630964b9177aff77](https://github.com/dj5927/BananaLinux-Duo/commit/37a66112e29decd7dadc1b77630964b9177aff77); new [SM hosted compile 51652384203](https://github.com/dj5927/BananaLinux-Duo/actions/runs/51652384203) queued. The actual compiled manifest still awaits independent verification. Existing local and Lite/Saturn runs continue without restarting or relabeling their pinned source.
- Final verified images remain **0/2**. No final runtime, full OTA or distribution claim.

## 2026-12-25 04:30 KST — kernel component and source verification

- **Duo Plus kernel component completed:** actual ARM64 Linux 7.2.6 Image 64,064,000 bytes, SHA-256 `8b6a86a78daa4956a98f5f354c34ef6626d8c9faf8216b306c4222f596c7093c`; 1,619 exact modules aggregate SHA-256 `dd25906e00e11b0126f44d85a24d92bcd0fe02e5ca37159cf51926dce58c4f52`. Controller and kernel receipts passed; separate model DTBs remain distinct. Verified component transfer completed, module dependency indexes and no-write symbol check passed. This is an actual kernel component, **not** a bootable image.
- Duo Plus local common build: 144 exact source archives verified, legal/rights validation passed; offline target-finalize underway. [New SM compile](https://github.com/dj5927/BananaLinux-Duo/actions/runs/51652384203) in progress with latest main `37a66112e29decd7dadc1b77630964b9177aff77`.
- Lite local: 182 exact source archives verified (archive-set SHA-256 `2908b8c490e96dc917e4da88f46fbed03953627ee9a554e4dfc009497b66c213`). Fresh legal receipt did not equal the reviewed receipt; gate refused as designed. Investigating exact receipt drift before any further admission. [Public Lite qualification](https://github.com/dj5927/BananaLinux-Duo/actions/runs/51641623777) still in progress.
- [Saturn compile witness](https://github.com/dj5927/BananaLinux-Duo/actions/runs/51648505178) in progress, legal witness passed. No source/rights gate was bypassed.
- Verified full SD images: **0/2**; OTA support source is present, actual image and activation qualification remain pending.

## 2026-12-25 04:40 KST — reproducibility investigation and continued builds

- Lite receipt comparison isolated exactly five local-package manifest origin cells differing solely by actual build workspace path; all 182 archive inputs, 128 target and 62 host rows, rights/notices and warnings otherwise match. Diagnostic column-only comparison recovered reviewed full legal receipt SHA-256 `96ab8a0c09279f7f43a3dacb9fe7d1afb9ba74b4cc7045c2b5e6139e82514a66`. No receipt was edited or gate bypassed. A brand-new actual canonical workspace has started the unchanged cold workflow, with fresh LLVM/source graph verification passed and new archive downloads active. Existing work/logs preserved.
- A strictly scoped origin reproducibility proposal and negative tests were backed up on [isolated branch a54073e134a103b5554088d080a1d47484afb743](https://github.com/dj5927/BananaLinux-Duo/commit/a54073e134a103b5554088d080a1d47484afb743); not merged or used by the active build. [Public Lite run](https://github.com/dj5927/BananaLinux-Duo/actions/runs/51641623777) still running.
- Plus: [new common compile](https://github.com/dj5927/BananaLinux-Duo/actions/runs/51652384203) running; private local target-finalize also active. Exact kernel module planned dependency closure 40 for Plus, 38 for Duo; no activation. Four canonical firmware inputs verified; 26 necessary Plus owner-private firmware rows remain unavailable from verified project inputs. No substitutes or unauthorized firmware retrieval.
- [Saturn run 51648505178](https://github.com/dj5927/BananaLinux-Duo/actions/runs/51648505178) completed failure at exact compile step: `VIDVulkanCInterface.h:24:10: fatal error: vdp1.h: No such file or directory`. Investigating pinned source include scope vs earlier independent ARM64 compile witness; no unchanged retry.
- Main remains `37a66112e29decd7dadc1b77630964b9177aff77`. Full verified SD images **0/2**; OTA activation remains gated.

## 2026-12-25 04:50 KST — reviewed Saturn fix and download retry

- Saturn failure was traced to upstream CMake gating its EGL/GLES renderer and essential compile macros on desktop OpenGL/GLX. The reviewed fix discovers genuine target-root-only EGL/GLES headers and libraries for Linux retro_arena USE_EGL, keeps other paths unchanged, and refuses absent target components. Actual pinned 929-source preparation, target-only configure with fatal desktop discovery stubs, four affected AArch64 objects, and empty target-root negative test passed. Compile verifier now also requires actual renderer macros and AArch64 objects.
- [Current main 4670b3c6c729a251d2cd830be06f4368688f8282](https://github.com/dj5927/BananaLinux-Duo/commit/4670b3c6c729a251d2cd830be06f4368688f8282) contains the narrow correction and exact GPU/SM source inventory lock updates. Source selections, rights, package recipe, graph and workflow digests unchanged. [Exact Saturn legal run 51655996708](https://github.com/dj5927/BananaLinux-Duo/actions/runs/51655996708) in progress; compile dispatch requires that exact legal success.
- Lite canonical cold acquisition stopped on ACL 2.3.2 upstream mirror redirect timeout after three attempts, before legal or compilation. Same canonical acquisition transaction retry is being prepared with original logs preserved, completed archives reverified, no previous noncanonical archives/receipts reused and unchanged offline legal/build gates. [Public Lite qualification](https://github.com/dj5927/BananaLinux-Duo/actions/runs/51641623777) continues.
- Plus local system build is compiling host Python after host CMake/zlib; [SM hosted compile](https://github.com/dj5927/BananaLinux-Duo/actions/runs/51652384203) continues. Kernel/module proof remains complete. 26 owner-private firmware rows remain required; no runtime qualification claim.
- Verified full SD images **0/2**; no active OTA/public binary.

## 2026-12-25 05:00 KST — scheduled progress checkpoint

- Lite canonical source retry passed the two previously failing ACL/attr archives using unchanged official source acquisition; remaining cold download/verification advances through host-localedef. No legal or compile result for this native run yet. [Older public Lite run 51641623777](https://github.com/dj5927/BananaLinux-Duo/actions/runs/51641623777) failed after the long build at static seal `sealed ELF contains RPATH/RUNPATH`. Investigating exact ELF and build origin; the static security gate remains intact. No duplicate unchanged dispatch.
- Plus native target-finalize is actively compiling GLib after host-tool progress; [SM hosted compile 51652384203](https://github.com/dj5927/BananaLinux-Duo/actions/runs/51652384203) still running. Actual kernel/module transfer and target-plan dependency closure already verified. Explicit owner-private gap: 26 exact firmware files totaling approximately 30 MiB are required for complete Plus assembly; project inputs did not provide them. A strictly metadata-only intake manifest/checker is prepared privately, no substitution/admission or public firmware.
- Saturn [exact legal 51655996708](https://github.com/dj5927/BananaLinux-Duo/actions/runs/51655996708) passed on `4670b3c6c729a251d2cd830be06f4368688f8282`, and [exact compile 51656677870](https://github.com/dj5927/BananaLinux-Duo/actions/runs/51656677870) is in progress bound to that legal receipt. Original failure reproduced under missing desktop GL; corrected target-specific build passed affected AArch64 compilation and missing-target negative test.
- Final independently verified full SD images: **0/2**. OTA support code present, activation and actual target qualification remain gated.

## 2026-12-25 05:10 KST — actual Lite filesystem compilation

- Canonical Lite transaction successfully completed 182 exact archive hashes (archive-set SHA-256 `2908b8c490e96dc917e4da88f46fbed03953627ee9a554e4dfc009497b66c213`) after upstream mirror retry. The unchanged native build has reached actual root-filesystem compilation (ALSA PCM objects observed). Exact fresh legal/admission receipt verification is being recorded independently. No cache or receipt imported from the failed noncanonical work.
- Earlier public static seal refusal occurs in first PPSSPP-SA202 executable dependency closure, exact offending ELF unknown. [Diagnostic-only source branch 37ad5d5e94c7bf2e78063cb36affd1812bc06008](https://github.com/dj5927/BananaLinux-Duo/commit/37ad5d5e94c7bf2e78063cb36affd1812bc06008) backs up relative ELF-path and RPATH/RUNPATH-tag refusal details with five fixture groups passing; acceptance unchanged. Not merged or used to alter the active build. Actual local target will be inspected read-only if required.
- Plus local SPIRV-Tools compilation and linking progressing; [hosted SM compile](https://github.com/dj5927/BananaLinux-Duo/actions/runs/51652384203) in progress. [Saturn exact compile](https://github.com/dj5927/BananaLinux-Duo/actions/runs/51656677870) in progress after legal success. No new full image; owner firmware gap remains.
- Exact main remains `4670b3c6c729a251d2cd830be06f4368688f8282`. Verified full SD images **0/2**.

## 2026-12-25 05:20 KST — exact native legal receipt verified

- Lite's actual fresh native canonical legal receipt independently verified byte-identical to the reviewed receipt, SHA-256 `96ab8a0c09279f7f43a3dacb9fe7d1afb9ba74b4cc7045c2b5e6139e82514a66`, zero errors and exact expected warning counts. Actual development-root-only admission receipt verified; no rights/notice override. The offline filesystem build is actively compiling PCRE2 after ALSA. Earlier public RPATH seal refusal remains under investigation pending actual target bytes.
- Plus local offline target-finalize reached Mesa graphics-driver compilation, 664/1462 tasks observed (component count, not full image percent). [Exact hosted SM compile](https://github.com/dj5927/BananaLinux-Duo/actions/runs/51652384203) and [Saturn compile](https://github.com/dj5927/BananaLinux-Duo/actions/runs/51656677870) remain in progress. Kernel and module verification retained; owner firmware gap unchanged.
- Verified complete SD images **0/2**; main unchanged `4670b3c6c729a251d2cd830be06f4368688f8282`.

## 2026-12-25 05:30 KST — SM common target compile SUCCESS

- [Exact hosted SM7750 common target run 51652384203](https://github.com/dj5927/BananaLinux-Duo/actions/runs/51652384203) completed SUCCESS at 05:29:45 KST on `37a66112e29decd7dadc1b77630964b9177aff77`. All 144 exact archives and offline legal checks passed, inert target-finalize verified 14 core ELF and source-package records. Actual Cortex-A53 Turnip manifest `freedreno_icd.cortex-a53.json` SHA-256 `e3fb2da22eb2ab3910f328e8b706194be6d08ed87df23c1ca05d5c8f59a1ebfa`; GPU library/loader evidence passed. No rootfs packing, firmware, owner assets, hardware/rights approval, release or artifacts from this run. Separate local system compile still actively building OpenSSL; original local source remains pinned and will be audited separately, not relabeled as this success.
- Lite native canonical build has independently passed the exact fresh legal receipt and is compiling SPIRV-Tools after GLib/PCRE2. Current static RPATH diagnostic proposal is source-only and pending actual target evidence. No sealed root yet.
- [Saturn exact compile 51656677870](https://github.com/dj5927/BananaLinux-Duo/actions/runs/51656677870) remains in progress after exact legal success, no unchanged repeat.
- Final verified full SD images **0/2**. Plus 26 exact owner-private files and actual image assembly/physical/OTA qualification remain pending; no unauthorized firmware or activation. Main remains `4670b3c6c729a251d2cd830be06f4368688f8282`.

## 2026-12-25 05:33 KST — Saturn exact compile SUCCESS

- [Exact Saturn compile 51656677870](https://github.com/dj5927/BananaLinux-Duo/actions/runs/51656677870) completed SUCCESS at 05:30:53 KST on `4670b3c6c729a251d2cd830be06f4368688f8282`, bound to successful legal run 51655996708. Evidence-only JSON artifact 17797529814 (8,037-byte archive, SHA-256 `73f4eb37c2f1445fbe5ddc39fd3b2de6e641cb4b58266f4d72b771fe27adbeda`) independently verified against exact source tree and identical legal receipt.
- Actual hosted AArch64 ELF 28,725,400 bytes, SHA-256 `b7801fcdc595128614cdaccfc16d8880a734b1ae1e5782e33aa8d032a67d1d2b`; target EGL/GLES dependency proof and actual renderer object/macro checks passed. No desktop GL/GLX/GLUT, Mali/Vulkan dependency, or RPATH/RUNPATH admitted. Hosted package explicitly compile-only: no runtime, deployment, OTA or published engine binary.
- Combined with the previous Flycast compile witness and today's SM common compile success, this resolves the separate engine/compile lanes without claiming boot success. Unchanged Lite and Plus local system builds remain active. Verified complete SD images **0/2**.

## 2026-12-25 06:00 KST — scheduled build checkpoint

- Lite native clean canonical offline build continues after exact 182-input and legal/admission checks: Mesa/graphics and earlier host components advanced; actual FFmpeg source compilation now observed. Existing static seal RPATH rejection diagnosis awaits finalized actual target. No final sealed filesystem or image yet.
- Plus native local common compile advanced through Vulkan stack, model-profile banana-ui source and actual AArch64 libretro core compilation. Sole observed local Turnip ICD matches corrected hosted manifest SHA-256 `e3fb2da22eb2ab3910f328e8b706194be6d08ed87df23c1ca05d5c8f59a1ebfa`; provisional installed-file observation only, not final audit. Exact hosted common compile 51652384203 remains successful; separate read-only corrected-audit comparison prepared for local terminal result. Kernel and module closure verified. Private prospective model overlay contract and negative tests prepared only as non-admitting source plans; no actual stage or runtime routes applied.
- Saturn compile 51656677870 and legal 51655996708 remain successful compile-only evidence. Current final image allowlists do not activate this unqualified native runtime. Separate physical/runtime and distribution gates remain.
- Final verified full SD images **0/2**. Owner Plus firmware inputs and staged model, storage, physical, and actual OTA gates remain. Main unchanged `4670b3c6c729a251d2cd830be06f4368688f8282`.

## 2026-12-25 06:20 KST — actual local SM target independently audited

- Exact local d8644a8 SM target-finalize completed all package compilation, RPATH/overlay sanity and target finalization at 06:17:13 KST. Original controller exited 2 solely because the old shared verifier refused the actual Cortex-A53 ICD name; original exit and permit preserved, not relabeled as success.
- Independent read-only audit using the separately reviewed corrected 37a6611 source passed on the unchanged actual target (14 cores and 12 programs). Before/after inventory identical: 5,926 entries, 4,327 regular files, 256,917,075 bytes, inventory SHA-256 `fca2587c98ae10ed5776fe35a2440f75794e79755ec527f0753fa8f9244081d2`; diagnostic receipt SHA-256 `618cac2503b6390e2b899139237fd1ecb325207ab48bb71c5a08a436cfe728f0`. GPU loader, Turnip and ICD bytes match corrected hosted audit; 13/14 cores and 10/12 program SHA match, remaining files same size/mode/dependencies but not identical bytes. No claim of whole-target byte reproducibility.
- This is an actual audited inert target, not a packaged owner root or bootable SD image. Model overlay/registry/staged-root receipt, full lawful firmware set (26 owner-private files missing), external carrier, physical game transport/storage, A/B and OTA gates remain. No bypass or device writes.
- Lite clean native Linux kernel compilation remains active; no sealed root yet. Exact SM and Saturn hosted compile successes retained. Complete independently verified SD images **0/2**.

## 2026-12-25 06:30 KST — Lite actual ARM64 kernel built

- Lite native Buildroot Linux package completed and installed Image and model DTB. Read-only observed ARM64 little-endian kernel Image 32,475,648 bytes SHA-256 `b1385ba9b1352d1df439feadbf74da0a13b561ac0b627704b228f3f8f7ee182c`; Duo Lite DTB 70,671 bytes present. This is an actual kernel component, not a final boot qualification. Current actual build is compiling ARMSX2 shaderc, 170 package build stamps observed (not a whole-image percentage). Exact archive and legal/admission receipts remain verified.
- Plus local 14-core/12-program inert target independent audit PASS retained with original old ICD failure preserved. Comparison evidence shows build timestamps/absolute source paths may contribute to three differing hashes; no whole-target bit reproducibility claim. Kernel and module receipts retained, model/owner firmware and actual independent staging and runtime/storage/OTA gates remain pending.
- Exact hosted SM 51652384203 and Saturn 51656677870 completed success; Saturn native runtime remains compile-only and is not activated by final-image allowlists.
- Actual complete verified SD images **0/2**. Main unchanged `4670b3c6c729a251d2cd830be06f4368688f8282`.

## 2026-12-25 07:00 KST — scheduled checkpoint

- Lite actual canonical offline build: ARM64 kernel and exact model DTB remain present; ARMSX2, PPSSPP-SA202, earlier emulator/dependency packages and Banana UI/daemon have reached install-to-target or subsequent package build. Current bananads native source/link compilation active, 186 package build stamps observed (not a whole-image percentage). No packed root or final sealed image yet. Original static seal remains unchanged; after actual finalized bytes, diagnostic-only read-only method is ready to identify exact RPATH/RUNPATH refusal if repeated.
- Plus actual local inert common target independent audit PASS, kernel/module receipts and source-only prospective model/staging checks retained. Owner-private 26-file gap and independent model/staged-root, physical/runtime/store/OTA gates remain; no further unqualified root/carrier activation.
- Successful exact SM and Saturn hosted witnesses unchanged. Main `4670b3c6c729a251d2cd830be06f4368688f8282`; full independently verified SD images **0/2**.

## 2026-12-25 07:20 KST — actual Lite packed root produced, exact seal cause isolated

- Exact canonical native Lite completed full source compilation, target finalization, and actual rootfs.squashfs 211,329,024 bytes SHA-256 `540ed41c34db6c42d06756f28bdf9f9e04a72d748cbc21f8df8a9b6940bb9c0c` at 07:15 KST, plus ARM64 Image/model DTB. Original run exit 1 at strict static seal `sealed ELF contains RPATH/RUNPATH`, matching earlier public failure. This is an actual packed but rejected development root, **not** an owner SD image. Original bytes/logs/permit preserved, no composition.
- Independent read-only exact staged-verifier trace identified first rejected file `usr/lib/libX11.so.6.4.0`, SHA-256 `325271f45b88dcf26bdc9408d77fe17ba7ea693cb54bb774858f54434eea70ee`, actual DT_RUNPATH tag with empty value. All seven engine + Turnip closure diagnostic identified 17 exact packed==target ELF providers with empty RUNPATH (no nonempty tags observed), and different eudev and libudev-zero providers sharing SONAME libudev.so.1. Diagnostic observation SHA-256 `7c6601b246d7792a2771e6d362dee44ece7d9a6ba5d7de772d274b42e496786c`; not approval or seal.
- Tracing actual source/install/finalization and dependency provider graph before narrow source correction. Strict static seal remains unchanged; no blanket removal, alternative provider substitution, old receipt relabeling or direct mutation. Need new reviewed exact admission/build packaging and actual successful seal before owner composition.
- Plus actual common audit and Saturn exact hosted compile successes unchanged; complete independently verified SD images **0/2**.

## 2026-12-25 07:30 KST — exact source correction and fresh build

- Actual 17 packed-equal libraries' original build RPATH came from pinned libtool/CMake package outputs; Buildroot's target sanitizer left empty DT_RUNPATH tags. Separate scratch-copy testing with pinned patchelf removed only these empty tags from all 17 exact paths, preserving NEEDED/SONAME, dynamic symbols, version information and file metadata. Original packed/target hashes unchanged. Strict independent seal still rejects any RPATH/RUNPATH.
- Actual finalized 739-ELF scan found seven libudev consumers; real eudev supplies every observed required versioned/default symbol, while libudev-zero lacks versioned requirements. For exact seven-SA owner-clean profile only, suppress conflicting zero target install (retain source build/staging/legal graph), require sole eudev provider/daemon and exact consumer ABI. Required/forbidden flags checked in both Make and Python; other configurations preserve normal target install. Scratch duplicate-provider negative and actual sole-provider positive passed; no original files modified.
- Reviewed source fixes, strict scope tests and exact five-local-origin receipt normalization merged into [main 985c9d0d9ef63b84816938de286fdb312ae23724](https://github.com/dj5927/BananaLinux-Duo/commit/985c9d0d9ef63b84816938de286fdb312ae23724). Root repeated 4 finalization + 5 gate + 4 sealed fixture groups PASS; exact GPU/shared SM source inventories rebound, workflow/rights locks unchanged. Fresh graph and legal checks remain required. [New exact hosted Lite run 51678662651](https://github.com/dj5927/BananaLinux-Duo/actions/runs/51678662651) queued; separate fresh owner-local exact main cold build authorized, no prior artifacts/archives/permits reused and original actual rejected root retained.
- Actual Plus audited inert target and previous compile witnesses retained. Complete verified SD images **0/2**. No gate waiver, incomplete OTA, or boot/runtime claim.

## 2026-12-25 07:40 KST — corrected CI dispatch input

- Exact hosted run 51678662651 stopped before source staging (6 seconds), because dispatch omitted the required exact `legal_source_head` input for integrated intent. No source compilation or new code defect was observed. Reissued with the exact reviewed current main SHA; [corrected hosted Lite run 51680068392](https://github.com/dj5927/BananaLinux-Duo/actions/runs/51680068392) queued on `985c9d0d9ef63b84816938de286fdb312ae23724`.
- Separate fresh local native build on the same SHA has passed exact source admission, LLVM and the actual 213-package/182-archive graph check; prior notice graph remains identical despite scoped target install correction. Genuine cold archive downloads ongoing, no previous root/cache/permit reused. The rejected original packed root remains preserved.
- Complete verified SD images **0/2**; SM and Saturn successful compile witnesses unchanged.

## 2026-12-25 07:50 KST — corrected native build admitted

- Fresh exact `985c9d0d9ef63b84816938de286fdb312ae23724` native cold acquisition verified all 182 archive hashes, archive-set SHA-256 `2908b8c490e96dc917e4da88f46fbed03953627ee9a554e4dfc009497b66c213`. Actual fresh legal receipt in a distinct workspace is byte-identical to reviewed receipt SHA-256 `96ab8a0c09279f7f43a3dacb9fe7d1afb9ba74b4cc7045c2b5e6139e82514a66`, zero errors and exact expected warnings. Scoped source inventory and fresh development-only admission passed; exact graph/license correctness after libudev target-scope and origin normalization changes verified, no old receipt reused.
- Real fresh offline root-filesystem compilation underway (host xz configure after lzo). [Corrected hosted Lite run 51680068392](https://github.com/dj5927/BananaLinux-Duo/actions/runs/51680068392) in progress. Prior rejected original root unchanged. No final seal yet.
- Complete verified SD images **0/2**. Plus common target/SM & Saturn hosted successes retained, owner/model gates pending.

## 2026-12-25 08:00 KST — handoff-ready build checkpoint

- Latest source: `985c9d0d9ef63b84816938de286fdb312ae23724`. Reproducible public Lite dispatch: workflow `duolite-public-rootfs.yml`, ref `main`, intent `seven-sa-integrated-rootfs-only`, legal_source_head `985c9d0d9ef63b84816938de286fdb312ae23724`. [Exact run 51680068392](https://github.com/dj5927/BananaLinux-Duo/actions/runs/51680068392) in progress; earlier omitted-input dispatch stopped before stage.
- Lite last passed gates: exact source admission, fresh 213-package/182-archive graph and hashes, actual legal receipt `96ab8a0c09279f7f43a3dacb9fe7d1afb9ba74b4cc7045c2b5e6139e82514a66`, fresh development-only admission. Current local offline compilation is host GLib after host util-linux (68 package stamps, not whole-image %). Next: complete target/payload build, exact sole eudev and empty-tag completion hook, independent packed static seal, then separately reviewed owner composition and boot-validation evidence. Prior actual rejected packed root preserved; not rebranded.
- Plus last passed gates: actual kernel/modules, hosted 14-core common compile, local actual inert 14-core/12-program independent read-only audit. Next: lawful exact missing 26 owner-private assets, model staging/registry/runtime technical receipts, external carrier/storage/physical and A/B/OTA qualification. No unqualified root or carrier created.
- Saturn exact compile/legal witnesses retained; no runtime/release admission. Verified final SD images **0/2**, no final image checksum or OTA activation proof until actual validated output.

## 2026-12-25 08:30 KST — Lite fresh build checkpoint
- Source: main `985c9d0d9ef63b84816938de286fdb312ae23724`, verified remote. Hosted [51680068392](https://github.com/dj5927/BananaLinux-Duo/actions/runs/51680068392) in progress at that exact head, workflow intent `seven-sa-integrated-rootfs-only`, legal_source_head same exact SHA.
- Lite fresh local: 182 source archives and legal audit previously passed; target Python and libtheora built, FFmpeg configuration underway; 136 built stamp directories (not a percentage). No new terminal error. Next gate: actual complete rootfs/boot output and strict release seal, then private image composer and checksums.
- Duo Plus: common compile and independent corrected audit passed (hosted 51652384203); real kernel/modules and inert common target retained, but model final composition requires 26 missing owner-only firmware inputs and further actual model/runtime/storage evidence. No fabricated input or unsigned update activation.
- OTA: implementation in source; device A/B, rollback, storage and signed-feed evidence still required for activation. Final verified SD images: 0/2. No public release artifact or OTA eligibility claim.

## 2026-12-25 09:00 KST — fresh Lite kernel completed
- Source main `985c9d0d9ef63b84816938de286fdb312ae23724` verified remote. Hosted [51680068392](https://github.com/dj5927/BananaLinux-Duo/actions/runs/51680068392) remains in progress at same head with intent `seven-sa-integrated-rootfs-only` and exact legal_source_head.
- Actual fresh Lite kernel Image 32,475,648 bytes SHA-256 `eec829059213f3aaabad99f43f96494da61dc51f196b05d62d5c14e946fc915f`; model DTB 70,671 bytes SHA-256 `d8af94a455f28b2b7e273931c867750033b3d21fdd8b959238c6902da5d156e0`. Actual libudev-zero staging completed without target install stamp/log, as narrowly intended. DuckStation legacy compiling after ARMSX2 install; 174 built stamps, no terminal failure. Full rootfs and strict seal still pending before private composition.
- Duo Plus common compile/audit passed; 26 owner firmware inputs and actual model runtime/storage evidence still outstanding. OTA source implementation retained, physical A/B rollback and signed update-feed activation not proven. Final verified images 0/2.

## 2026-12-25 09:30 KST — fresh Lite rootfs built; strict final gate rejected
- Source main `985c9d0d9ef63b84816938de286fdb312ae23724` verified remote. Hosted [51680068392](https://github.com/dj5927/BananaLinux-Duo/actions/runs/51680068392) in progress, same exact legal_source_head and integrated rootfs intent.
- Actual local new packed rootfs 211,316,736 bytes SHA-256 `7fc6c26293b34466562e3c43de8e362c73233b8eb1723b136395c81da9210f8f`. Pre-compression audit passed, 17 exact empty RUNPATH corrections and sole eudev provider proof emitted; all target packages compiled (211 built stamp directories). Strict post-pack workflow subsequently reported `unqualified menu or existing core route changed`. Investigate exact differing route and baseline before any correction. Do not bypass gate or compose from unqualified root.
- Plus firmware and actual model/runtime/storage evidence still pending. OTA source implementation present, activation unproven. Final SD images 0/2.
