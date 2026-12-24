# Duo Lite alpha6: four separate source-core qualification candidates

Baseline: alpha6 commit `e05814a010be52a0eeb84ad674ca0f11498a9e53`, tree
`39852458a81d876552e8e200cc719bae72277b25`. Previous qualification receipt:
[review/lite-after-alpha3-parity](https://github.com/dj5927/BananaLinux-DuoLite/tree/3f5ba69a61985b2513e32a33ee659afae8cedefa),
tree `4752b9269fe36059d3612c0b2facc3c402b6ce50`.

The alpha6 source proposal did **not** activate packages. The private beta1 candidate now enables the four scoped package targets for an actual build; it must pass ELF/notice/size and independent image verification before delivery. The 1 GiB A/B slots, existing eight cores, RG DS/SM7750 and user custom routes are unchanged. No ROM/BIOS is shipped.
Those remain gPSP, mGBA, Gambatte, FCEUmm, BananaNES, Snes9x, PicoDrive and
Genesis Plus GX. The four candidates to qualify in this beta1 image are:

| Optional package | Exact source pin | Existing independent proof |
| --- | --- | --- |
| Beetle WonderSwan | [4b01295](https://github.com/libretro/beetle-wswan-libretro/commit/4b01295838ea89e3f1355bbe4cb5cf98aa6108cd) | Cortex-A73 AArch64 source-built; loader/API 1/init/deinit |
| Beetle NeoPop | [a50d5ac](https://github.com/libretro/beetle-ngp-libretro/commit/a50d5ac288a81f2104ddf43195a4efdd15c72227) | Same package-only proof |
| PCSX-ReARMed | [7392607](https://github.com/libretro/pcsx_rearmed/commit/739260736b4d6ab22921ffd2391762476199c434), [libpicofe gitlink a269738](https://github.com/notaz/libpicofe/commit/a2697389e76744cfa0c56c13a172845c45ede719) | Same proof, ari64/NEON, no physical optical probing |
| Beetle PCE Fast | [2e08e70](https://github.com/libretro/beetle-pce-fast-libretro/commit/2e08e70fdb558ad865b738d48ffab5b03c4716e7) + byte-identical prior Lite patch | Earlier exact ARM build, prior source reconciliation/ROM-free ABI, synthetic MODE1/2048 sector equivalence |

`portable-core-contract.json` records exact pins, notices and their
observed source bytes. All four recipes declare GPL-2.0 for the main core;
preserve corresponding source as well as the new scoped notice files. The
PCE/PCSX packages preserve the associated redistributable subcomponent
notices (e.g. libchdr, LZMA, Zstd, Tremor and miniz as applicable); do not
lose per-file notices from the pinned archives or PCSX gitlink. A future
binary delivery still needs its exact corresponding-source/legal-info
artifact. This patch ships neither the previously tested files nor a new
build. Do not infer license clearance for FBNeo/BananaSNES or any native
standalone from this four-package approval.

## Later package and payload qualification

1. Run `python3 -B tools/duolite/configure-portable-cores.py BUILDROOT SCRATCH`
   with an existing exact Buildroot 2026.02.3 checkout. It resolves stock
   and candidate in fresh scratch and refuses all Kconfig differences
   other than these exact four package symbols. It prints a command for
   the **four package targets** only; it does not run it.
2. Candidate packaging installs the exact core libraries and notices, no
   original games or firmware. The Lite stock registry admits seven
   routes only when their executable launcher, AArch64 DSO, required
   libretro exports, native runtime dependencies and hashed notices are
   present. This doesn't override a user config, force BananaFront or
   import a new PS1 frontend; the existing RetroArch and PS1 wrapper stay
   selected exactly as in the shared registry. Before a public/OTA build,
   observe the Lite PS1 first-run defaults and keep any user-selected
   alternative core, saves and overrides intact.
3. `pce-cd-iso` is installed only with the exact Lite PCE patch. It adds
   the stock **CD** shelf extension, not HuCard. Lone ISO is a single
   MODE1/2048 data track, not a substitute for CUE/CHD with CD audio.
   The user supplies their own System Card BIOS using the existing
   `.41` system-directory/profile flow. Commercial BIOS/ROM files are
   not in any recipe or emitted by fixture tests.
4. For any later candidate, after obtaining a normal compressed
   `rootfs.squashfs`, run:
   ```sh
   python3 -B buildroot/board/duolite/verify-portable-core-stage.py \
     --target /canonical/target \
     --common system/rootfs/etc/banana/systems.conf \
     --squashfs /canonical/rootfs.squashfs
   ```
   It verifies actual LZ4 SquashFS length, actual contents for all four
   core ELF files/notice files/registry and capability marker, rejects
   known user-only commercial BIOS filenames, and requires at least
   **16 MiB reserved inside each unchanged 1 GiB slot**. The final image
   must separately pass the existing GPT/A/B/boot/OTA checks. Compressed
   size of a future full build is unknown; a small package sum is not a
   prediction of rootfs fit.

## Tests and current limitation

The short tests use exact prior ARM core receipts as inputs, plus
synthetic active-core/launch witnesses for fixture-only staging. A small
LZ4 SquashFS fixture covers byte-for-byte proof, foreign machine and
truncated ELF, missing/corrupt license notice, escaped/wrong link and stock
route, absent marker, commercial BIOS name, and both size limits. Run
`system/tests/duolite-portable-admission-test.py --fixture-root FIXTURES`
with such an audited root and host binutils / squashfs-tools installed.
This does not compile a new core or a full candidate, and doesn't run a
game, prove JIT execution, PS1/PCE game audio, display, controller, case or
save-state compatibility on the handheld. Package build and physical
game acceptance remain pending for any future active release.
