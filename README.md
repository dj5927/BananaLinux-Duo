# BananaOS Duo — source preview

Community RG DS-derived port work for Retroid Pocket Duo Lite, with Duo and Duo Plus research kept separate. This initial repository is a clean source preview, not a flashable image, release, or OTA feed.

- The owner-independent Duo Lite source seed configures 14 candidate libretro cores, including a reviewed source-only Kairo98 repack. This is configuration intent, not a claim that those binaries were built or tested.
- The code retains selected BananaOS/RGDS and ROCKNIX donors, license notices and per-package source pins. See [THIRD_PARTY.md](THIRD_PARTY.md), [component sources](docs/PUBLIC-PREVIEW-COMPONENTS.md), and [source-only profile](docs/DUOLITE-PUBLIC-SOURCE-CANDIDATE.md).
- No vendor/owner firmware, proprietary emulator binary, BIOS, game, private history, or OTA payload is provided. The profile is incomplete and cannot boot on its own.
- The manual public Actions rootfs workflow is present but deliberately fail-closed: final rights, exact download closure and build lock are not approved. Do not bypass its guards. No binary upload or release job is configured.
- Native/standalone emulator support is still being developed. Duo/Plus hardware and owner firmware verification are separate and aren't asserted by this source preview.

Please do not flash this source tree. Build and physical validation are pending. Existing private development images are not reproduced by this preview.

