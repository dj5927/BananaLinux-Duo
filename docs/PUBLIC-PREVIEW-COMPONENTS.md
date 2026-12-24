# Source-preview component attribution

This document describes the clean owner-independent source input only. It does not attribute any private image or claim that this rootfs builds, boots or is deployable. The precise donor pins and individual source-license terms remain applicable. No final Buildroot legal-info/source-rights lock has been approved.

| Requested core | Source location / exact version | Recipe license |
|---|---|---|
| libretro-banananes | https://github.com/Bananalinux/BananaNES; 314422eb4d52f054d4ffce39f3bfac87e8502bcc | GPL-2.0 |
| libretro-beetle-ngp | https://github.com/libretro/beetle-ngp-libretro; a50d5ac288a81f2104ddf43195a4efdd15c72227 | GPL-2.0 |
| libretro-beetle-pce-fast | https://github.com/libretro/beetle-pce-fast-libretro; 2e08e70fdb558ad865b738d48ffab5b03c4716e7 | GPL-2.0 |
| libretro-beetle-wswan | https://github.com/libretro/beetle-wswan-libretro; 4b01295838ea89e3f1355bbe4cb5cf98aa6108cd | GPL-2.0 |
| libretro-fceumm | https://github.com/libretro/libretro-fceumm; fb919fb6fa881aaa6279b765d480220579e5c606 | GPL-2.0 |
| libretro-gambatte | https://github.com/libretro/gambatte-libretro; b14881d382d251c75dcf465ccc9e0f1e1bb39ca9 | GPL-2.0 |
| libretro-genesis-plus-gx | https://github.com/libretro/Genesis-Plus-GX; 51348f65738b0c75f4b8b4488fbc67645e3769af | Genesis-Plus-GX (noncommercial) |
| libretro-gpsp | https://github.com/libretro/gpsp; 5819380c2ffb0900219d700a382ee68c464ebb99 | GPL-2.0 |
| libretro-kairo98 | $(BR2_EXTERNAL_BANANA_PATH)/../system/kairo98; 1.6.3-1 | GPL-2.0-or-later, BSD-2-Clause, BSD-3-Clause, MIT, public domain, Unlicense, MIT-0 |
| libretro-mgba | https://github.com/libretro/mgba; 7a12d6d4b9acb14c0ae62c9166b6a2f3d08007f6 | MPL-2.0 |
| libretro-pcsx-rearmed | https://github.com/libretro/pcsx_rearmed.git; 739260736b4d6ab22921ffd2391762476199c434 | GPL-2.0 |
| libretro-picodrive | https://github.com/libretro/picodrive.git; 1890c2932234c9d30f4cd3851d02228baae8f09e | MAME-like (non-commercial) |
| libretro-snes9x | https://github.com/libretro/snes9x; f79edacc82d318420d463403b02bd7f4c2582566 | Snes9x (non-commercial) |
| libretro-swanstation | https://github.com/libretro/swanstation; 631f0fb31b809e0f889d7c551fe695788e39c1d3 | GPL-3.0 (main), bundled component notices |

Kairo98 source-only repack SHA-256: 021ec5c90847c8cd5732bb048728b17f5043176932de7232d4e27da6d0050843. Optional artwork, drive-sound samples and PGO omitted, native source and original notices preserved; see pinned recipe hash.

RGDS userspace and ROCKNIX hardware donors, Linux 7.3.5, Buildroot 2026.02.3, BananaFront, RetroArch, Mesa and font assets retain the exact original component notices in THIRD_PARTY.md, board provenance, package recipes, UI donor UPSTREAM and license directories. The ROCKNIX distribution source is pinned to 21d9dc6759cc3016c2e2e7244574c0e6a5a6bcd8; Buildroot exact commit 679b9ead7620bbf193620d1ebf56f53c1764d37a. RGDS base c7fbeb2a728c99e79fb744cd1265351296e4b0c4 and old board donor 75082d42dae3904f8335be9c1d5361359cce4e85.

Unresolved source/asset rights, exact nested downloads and source-completeness obligations must be independently closed before any public build unlock. No vendor firmware or proprietary runtime is offered. Optional GBADS, BananaDS, Kyuhachi, EasyRPG, PPSSPP, Saturn/Dreamcast and other emulators are inactive candidates only; no claim of physical validation.

## RetroArch UI assets: separate non-audio source subset

Exact upstream pin d9f969054dc7fbb6fa89519036d2b971e0855b51, selected-source archive SHA-256 92bfe0a748130ac5f0e49306131acaf4ba55311c17d030ae1440e02b35613b5e. 1704 original required source blobs and original attribution/18 exact and generated notice files retained. The redundant historical Spoqa Korean fallback is omitted because the existing pinned Nanum Gothic replacement produces the same final target path/bytes. No audio/BGM, unrelated media, owner hardware payload or final rights approval. The target visual asset path/hash fixture matches the prescribed original selection after its Nanum overwrite (1704 paths). Source credits and raw path/Git blob/SHA256 manifest live inside archive notices, full corresponding-source and legal-info rights remain pending.

Ozone and XMB monochrome platform/product names and pictograms identify emulated systems. Their respective marks belong to their owners. Attribution to RetroArch asset contributors and the original source, including CC BY 4.0 copyright notices and individual font terms, is preserved; this project does not claim separate trademark rights, affiliation, endorsement or permission for unrelated branded goods. The selected-source archive is not a firmware/image redistribution grant.
