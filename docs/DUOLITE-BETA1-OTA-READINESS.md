# Duo Lite beta1 OTA readiness — source-only, not a public firmware release

Version is **0.8.0.41-beta1** (RG DS 0.8.0.41 common version retained).
The independent board/family remains `duolite` / `duolite-rgds-v1`.
A future authorized GitHub prerelease tag is `v0.8.0.41-beta1`, with exactly
`banana-duolite-rgds-0.8.0.41-beta1.update.tar` and
`SHA256SUMS-duolite-rgds.txt`. A source-only release without these two
artifacts is not offered as OTA.

## Alpha6 migration and rollback

The authenticated alpha6 e05814a010be52a0eeb84ad674ca0f11498a9e53 artifact
(qualification run 51376969618, tree 39852458a81d876552e8e200cc719bae72277b25)
has no immutable `/etc/banana/update-enabled`, and physical boot was not
verified in its independent receipt. Its Settings helper and updater both
deliberately deny update actions. Copying a flag to /data, choosing another
feed or changing the number cannot safely activate that old root.

Do not overwrite a working alpha6 card for the first beta qualification.
Use another dedicated external SD using a **private owner-provisioned** image
with the same validated FAT16 boot and 1GiB A/B root layout. Keep the original
card intact. The Settings backup covers settings/themes, not ROMs, BIOS,
in-game saves or states; copy those separately. Verify initial boot and
settings restore on the new card; confirm both physical panels, input,
radio, sound, suspend/reboot, and native engine paths. A read-only release
check is not A/B proof.

Once future firmware rights, exact image and model-specific physical
qualification have been independently approved, a future release-policy
commit can add the immutable marker via an explicitly selected candidate
build. The current post-build always removes it, the qualification verifier
must reject it, and non-qualification packaging is forbidden. There is no
on-card or environment override to authorize this beta. Old alpha6 requires
this first separate-SD bootstrap or a separately reviewed owner-local bridge;
the disabled updater must not silently write an inactive slot.

The prepared updater accepts the exact beta version, normalizes legacy
`-duo-alpha.N`/`-duo-beta.N` to ordered stages, rejects same/older apply,
and validates the exact family/tag/package/checksum URL associations. It
checks SD device type and root, exact A/B geometry and writable data on the
same SD before any card cleanup/remount. It extracts only fixed archive
members with verified hashes and rechecks staged bytes. A successful update
preserves the current slot kernel/DTB and recovery BLS entry, verifies the
inactive root by read-back, and commits the new default only after complete
payload and metadata checks. Never erase p4. Rollback uses the preserved
OpenABL recovery entry/known-good slot, not a downgrade archive; a rollback
to disabled alpha6 may need the physical boot menu, not its update page.
Boot-entry logic is fixture-tested, not physical power-loss evidence.

## Why publicly redistributing today's image or OTA is prohibited

The alpha6 artifact inventory includes vendor firmware and the underlying
ROCKNIX_EXTRA_FIRMWARE package explicitly sets REDISTRIBUTE=NO. The firmware
is stored inside the compressed immutable root, and Lite rcS serves pending
`/sys/class/firmware/*/loading` from /lib/firmware *before* mounting /data.
A data-folder-only firmware overlay therefore is not a qualified boot
solution. Adding a tar/OTA or binary delta can redistribute precisely the
same restricted bytes even if filenames are absent. Do not publish them,
old artifact copies, or compressed patches containing them.

A future firmware-free updater is plausible without a new late firmware
loader: distribute a genuinely clean root component containing no restricted
bytes and use verified owner-held local firmware to reconstruct a complete
inactive SquashFS before it is booted. This is a **design**, not an active
path. It must:

1. Produce a clean-root build before compression (not a binary diff of a
   donor root), independent permissions/source and component manifests, and
   no proprietary blob in any nested artifact, tar, cache or work log.
2. Use an explicit path on the owner's device/computer to the authorized
   existing local source, a versioned allowlist of expected firmware paths,
   hashes, sizes and modes; verify before and after insertion. Never import
   arbitrary whole vendor trees, send the bytes elsewhere, or infer missing
   local data. No proprietary content should be in the public manifest.
3. Prefer owner-PC reconstruction with audited host tools, isolated metadata-
   preserving extraction and exact Buildroot SquashFS4 LZ4 settings. Preserve
   modes, numeric owners, xattrs, symlinks and special nodes; no unsafe
   links/traversal. Compute a new signed/verified local manifest and digest,
   seal the exact kernel/DTB/initiated root; enforce root <=1GiB. The device
   shipped in alpha6 does not provision target mksquashfs/unsquashfs.
   On-device assembly requires explicit new target tools, sufficient RAM
   and free p4 workspace, power-loss and resource tests before consideration.
4. Physically qualify an owner-local reconstructed candidate (including all
   early firmware consumers) and its recovery/first-boot path; inspect the
   final artifact and target runtime, never just a package or fixture.
   Audit a negative where absent/corrupt owner-local firmware refuses staging
   before touching a root/p4. Verify both interrupted writes and rollback.
5. Only after source, licensing, public feed and exact artifact/model
   qualification are settled may the release-policy gate be changed. Public
   packaging remains off until the actual distribution mechanism is safe.

The present `--qualification-only` packager is private-owner work only,
explicitly rejects an enabled-root marker and creates a qualification-only
notice. It is not a public download or device OTA.
