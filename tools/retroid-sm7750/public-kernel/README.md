# SM7750 public kernel-only compile qualification

The manual workflow runs only on the public main branch of
`dj5927/BananaLinux-Duo`, with the explicit reviewed commit. It materializes
only three exact text helpers under this directory. It does not build a rootfs,
install modules, construct an SD image, activate a model, use private cache,
download firmware, or upload compiled binaries. The JSON result is a hash and
ELF/DTB/module inventory witness in the runner log, not a release or boot proof.

The source helpers are retained under this repository's MIT license and
verified exact SHA-256s. The kernel is Linux **7.2.6**, from the official
kernel.org source archive, with the upstream COPYING and LICENSES retained.
The 378 exact text input paths (373 ordered kernel patches, two model DTS,
configuration and order/base metadata) are pinned to Armada public source
commit `ace4239ce689e4dc24eea1dca7f45684eb9e9702`, under
`packages/kernel/`. Their Git blob OIDs/sizes are checked, not inferred from
an unpinned branch. The donor root LICENSE.md is independently fetched as
text and hash-checked; Linux kernel and patch-specific source SPDX/copyright
notices remain in the prepared source tree. The donor license is not a grant
for any separate firmware, calibration, proprietary driver, image or binary.

The cross compiler is the official Bootlin aarch64 glibc stable 2025.08-1
archive (GCC 14.3.0), pinned to the Buildroot 2026.02.3 recorded hash and
checked before extraction. Ubuntu Noble pahole 1.25-0ubuntu3 amd64 is a
pinned package, extracted locally, with the kernel's BTF configuration
required; no unsupported fallback/disabling of BTF is allowed.

After the cold source fetch, patching and Kbuild run offline with no
repository credentials. The standard runner must have sufficient disk space;
the workflow fails closed rather than switching runners or deleting other
files. Real hardware, model-specific owner firmware and runtime qualification
are entirely separate.
