# Duo Lite 0.8.0.41-beta2 private qualification candidate

Beta1 is the separate pinned private SD image qualification. This source
iteration does not overwrite Beta1 artifacts and remains in the immutable
`duolite-rgds-v1` family with OTA disabled. The firmware-excluded owner-root
prototype is intentionally pinned to Beta1; the Beta2 source must not reuse it
without a new independently verified boot, module and version contract.

The stock RGDS 0.8.0.41 C.UTF-8 locale generation is restored; the real
Alpha5 ARM64 libc lacked locale data, and isolated QEMU reproduced ASCII
fallback. The actual new target archive and UTF-8/CP949 probe are checked
before accepting the image. ROM template substitution is one pass only:
characters, spaces, quotes, literal tokens and distinct filename bytes are
preserved without renaming existing ROMs or saves.

This iteration adds SwanStation as an optional Software-only RetroArch PS1
candidate, keeping PCSX-ReARMed as the stock default, compatible first-slot
raw SRAM and distinct states. The fresh official image must pass its actual
packaged ARM64 ROM-free runtime/notice/lease checks. Device and game testing
remains outstanding. Kairo98 is also an optional PC-98 RetroArch candidate
with native CPU video, a verified lower keyboard/mouse route requirement,
protected writable disk copies, and no state actions because its core does
not implement serialization. Real exFAT/physical input testing is pending.

The source-qualification lanes for BananaDS, GBADS, EasyRPG, Flycast
and standalone PPSSPP are not activated by their presence in this tree. Each
respective owner and license gate remains fail-closed; no uninstalled core is
advertised, no commercial ROM/BIOS or user save is included. EasyRPG's separate
package-only workflow is a private ARM runtime qualification, not a bootable
image or a physical-display receipt. Source-only additions may be compiled
and tested separately without changing the factory or public OTA configuration.
