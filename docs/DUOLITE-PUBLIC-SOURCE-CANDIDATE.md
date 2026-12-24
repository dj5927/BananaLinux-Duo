# Duo Lite public-source candidate: incomplete local root only

This is a **separate**, source-only publication candidate, not a flashable image and not public OTA. It does not change the private project's original image workflow, history or owner data. Do not use any RG DS or SM7750 image/firmware for Lite.

## First export

Use a fresh local directory and an explicitly reviewed blob-level allowlist, not a clone preserving the private Git history. Verify actual blob SHA-256/modes and license notices. Copy only approved source/asset entries; never follow source symlinks into user data. Omit every path in `tools/duolite/public-source-omissions.json`, and the entire private workflow and OTA directories. The published source must not include raw vendor files, private run evidence/history, caches, credentials, gameplay recordings, saves, opaque archives or unreviewed prebuilt binaries. The private audit ledger preserves omitted path/digest reasons without exporting their payloads.

The four Glass source-photo families and both Glass theme JSONs are omitted in this first profile because the input pictures' grant is not established; default Rnds and reviewed source-native themes remain. Keep the old private files untouched. The inactive PokeDaisy Store logo is omitted. Do not use a public icon download as a workaround for missing rights. Preserve the seven actual OFL UI font files, corresponding notices, source-derived Activity/Randomizer baked headers and reviewed MIT/CC/GPL icon/asset provenance.

## Buildroot-only proof

This public wrapper uses the pre-existing owner-clean generator and sentinel, with a separate safe seed. The private ordinary image defconfig and root Makefile are deliberately not in the first export, so the normal private image target is not an entry point. Kairo98 uses a separately reviewed, source-only repack of its pinned snapshot; optional PGO, artwork and drive-sound samples are omitted, native compiled source and all licenses retained, and FONT.BMP is byte-reproducible from Shinonome BDF and the BSD-only NP21/W glyph source. Current expected target set is **14 candidate libretro cores**; this is configuration intent, not physical validation. NanoDS, BananaDS native pilot, FBNeo and other dormant routes remain off.

Using the official Buildroot 2026.02.3 exact commit `679b9ead7620bbf193620d1ebf56f53c1764d37a`:

```sh
python3 tools/duolite/prepare-public-owner-clean-config.py --out /private/new-public-owner-build
make -C /path/to/buildroot O=/private/new-public-owner-build \
  BR2_EXTERNAL="$PWD/buildroot" \
  BR2_DEFCONFIG=/private/new-public-owner-build/owner-clean.defconfig defconfig
python3 tools/duolite/prepare-public-owner-clean-config.py \
  --verify /private/new-public-owner-build/.config
make -C /path/to/buildroot O=/private/new-public-owner-build \
  BR2_EXTERNAL="$PWD/buildroot" rootfs-squashfs
```

Never call a normal image or OTA target. Final staging retains the original 17-file firmware exclusion policy and `owner-root-incomplete` marker, no firmware or factory-image packages, and unchanged post-image refusal. An actual clean Buildroot root build and independent compressed-root/source/licenses review must precede any public release of more than source.

## Owner-local boot is a separate future gate

The existing matched private Beta1 root+boot pair has a separate verified owner-local path for an owner who already holds the exact lawful original Alpha6 image. Do not upload that reconstructed image or reuse a private donor image for another device. This public source seed is based on the newer source; the historical `reconstruct-owner-root.py` and `qualify-owner-clean-component.py` still pin Beta1, and its private boot component recorder checks the private branch and same run. Do not change those guards, spoof environment, normalize binary differences or infer compatibility. A newer component requires a distinct locally recorded proof binding exact public source tree, actual clean kernel, DTB, configs, module inventory, root bytes, and legally obtained per-model owner firmware; independent physical removable-SD boot and A/B rollback remain required. The public source candidate is intentionally unable to turn arbitrary newer components into a bootable owner image or OTA.
