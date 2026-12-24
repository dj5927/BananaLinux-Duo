# Flycast2021 actual source/asset notice review and private link workflow

Scope is ROCKNIX Dreamcast **libretro**, not standalone Flycast or EasyCast.
The exact previously linked AArch64 266-object set is preserved in
`flycast2021-arm64-objects.txt`. It predates the new licensed HLE font;
the existing ELF is not qualified to redistribute. The private CI
workflow `duolite-flycast2021-private.yml` is manual-only, exact private
main, native Ubuntu 24.04 ARM64, not the Lite Buildroot sysroot.
It applies all exact pinned package patches and same make flags, compiles
offline with -MMD/-MP, compares all 266 objects and enumerates every
local compiler input with SHA256. Missing depfile, changed object set,
unexpected input outside source tree, missing ABI, wrong architecture,
GLES refusal failure or malformed VMU stops qualification. System headers
are excluded from -MMD and covered only by recorded Ubuntu package
versions and ELF dependencies, not yet a Lite target-license manifest.
The CI retains evidence only, not compiled ELF, archive or ROM. No owner
certificate, registry activation or firmware image is created.

## Font corresponding source fixed for new builds

The existing source header attributed its 97 12x24 glyphs to Jim
Knoble's Neep Bold but byte comparison of all original Latin-1 Neep
Bold sizes/variants from the author archive did not reproduce its edited
glyphs. Do not assert that the original BDF regenerates the old array.
Instead replace only the optional HLE BIOS fallback font, preserving
97 glyph slots, 36 bytes/glyph and order (macron, ASCII 33–126, yen,
no-break space; no new Japanese coverage). No real BIOS or external
user-supplied font is modified.

The unmodified preferred BDF and original README/notice are retained
under neep-source. Source:
https://deb.debian.org/debian/pool/main/x/xfonts-jmk/xfonts-jmk_3.0.orig.tar.gz
SHA256 d5699451d8bd13b2ce7ac7856ac46b62e0ba82647f8ac0cd180ee424fe715d31;
archive original files and notices also documented
https://sources.debian.org/src/xfonts-jmk/3.0-3/README.
Author copyright 1998 Jim Knoble, GPL-2.0-or-later, preferred source
required when distributing font. Exact archive BDF SHA b15e432d...,
README 3ef3073b... verified in the generator. GPLv2 full text already
provided by pinned core LICENSE. Generator packs original 12-bit BDF
rows into tight MSB-first 36-byte glyphs, retains source+generator+notice
inside patched corresponding source tree and replaces the old header
only when pinned old SHA matches. Actual generation PASS, 3492 bytes,
SHA256 21524e7926c3c30b103d08d8caf2ad93140dbf949b1e55ab60652e2db6ee7134,
generated header SHA 5c6d73dc3eb2e343c42c3608a49a0b78ba3eaa8ec6819dde212858329084f101.
Visual design changes slightly because the actual BDF is thicker than
the prior modified font. This is not a claim of full HLE BIOS glyph
compatibility or gameplay; existing real BIOS choice is untouched.

## Actual compiled family witnesses (not yet complete legal admission)

The exact SHA witnesses below are from the actual pinned source used by
the earlier native ELF link, not unrelated current repositories. The
complete dependency input closure from CI must be associated with each
applicable original notice, and linked runtime/OS corresponding source.
Preserve full original license texts rather than inventing SPDX labels.

| Compiled or included family | Witness / notice |
| --- | --- |
| Flycast/Reicast/nullDC core | root LICENSE GPL-2; actual file headers predominantly GPL-2.0-or-later |
| libchdr | core/deps/libchdr/LICENSE.txt, BSD-3-Clause Romain Tisserand; dr_flac.h offers public domain or MIT-0 |
| miniupnpc | core/deps/miniupnpc/LICENSE, BSD terms |
| picoTCP | COPYING and LICENSE.GPLv2; actual source needs individual license reconciliation |
| libzip | zip_add.c and peer file headers, Dieter Baron/Thomas Klausner BSD-3-Clause |
| libelf | elf.cpp, University of New South Wales permission / redistribution conditions |
| vixl | aarch64/assembler-aarch64.cc and peer files, VIXL authors BSD-3-Clause |
| xxhash | xxhash.c, Yann Collet BSD-2-Clause |
| zlib | zlib.h, Gailly/Adler Zlib |
| LZMA SDK | 7zArcIn.c, Igor Pavlov public domain; inspect actual remaining SDK units |
| stb | stb_image.h and stb_image_write.h, public domain/MIT alternative; retain notices |
| MD5 | md5.cpp, Colin Plumb public domain |
| SHA-1 | sha1.cpp, Nettle LGPL-2.1-or-later, Peter Gutmann/Andrew Kuchling/Niels Moeller; preserve exact LGPL terms and source rights |
| SHA-256 | sha256.cpp Brad Conte attribution, author's public-domain grant at https://github.com/B-Con/crypto-algorithms; exact vendored modified file source must remain |
| libretro-common | libretro.h MIT, individual implementation headers may vary |
| GLM included headers | vendored detail/setup.hpp version 0.9.9.5; need matching original license and all included notices |
| Naomi ROM metadata | naomi_roms.h explicitly attributes MAME-derived metadata LGPL-2.1-or-later; metadata is not a shipped game ROM |
| CDI/coreio | cdipsr.cpp and coreio.cpp present in link; no standalone notice in these files; verify original source ancestry, do not infer blanket license from directory |
| Neep Bold | new exact GPL preferred source described above |

The witness hash list is `flycast2021-notice-witnesses.sha256`.
SHA-1 LGPL and Naomi MAME metadata were previously missing from the
provisional broad notice list. More detailed review is mandatory before
redistribution (full LGPL license, exact corresponding source and notice
bundle; preserve applicable relink/source requirements).

## Embedded-data review: remaining blockers

No BIOS or ROM was used by software tests. Source scan identified the
prior stale VMU compressed array, already replaced by spec-generated
blank card, and old font array replaced above. The previous linked candidate
contains sixteen named NAOMI game-specific EEPROM default dump arrays
in `naomi_roms_eeprom.h`. File has a GPL attribution but raw array
provenance is not independently established. They are default settings
data, not the actual ROM, but we do not treat an upstream code-level
license alone as proof of rights to every game-specific payload.
The new dormant Dreamcast-only build removes all sixteen exact pinned
arrays (SHA fbdacb1b... checked), removes header include and replaces
each per-game default pointer with null. No old raw dump bytes in the
new patched source. Scope this candidate to Dreamcast only: reject
arcade formats (including mixed-case), persisted Naomi/Atomiswave
system options, nested/arcade entries in playlists, invalid disk
replacement and initial-image paths. The valid content set is
chd/cdi/elf/cue/gdi/m3u; a standalone empty path still supports the
prior explicit BIOS boot. Actual libretro/Naomi translation units
passed ARM64 compiler syntax checks and extracted exact path predicate
passed QEMU ARM64. New linked ABI fixture verifies direct, configured,
mixed playlist and disk swap rejection before hardware context; full
link/actual fixture execution is still pending private CI. The stock
RG DS emulator and original registry remain unchanged. No user
BIOS/VMU/save overwritten. Arcade support is explicitly excluded from
this candidate, not removed from other engines. Do not enable a
Dreamcast registry row with arcade extensions when eventual owner
admission is considered. Additionally review
the modem register/DSP RAM initializers (`hw/modem/modem_regs.h`) and
the 32768-entry SH4 sine coefficient table (`hw/sh4/sh4_rom.cpp`) for
generation/rights provenance; numeric hardware modeling tables are not
general BIOS ROMs, but origin is not documented in the local initializer.
No separate images/fonts/BIOS/ROM files detected in core tree inventory.
No Vulkan, glslang or xBRZ objects were compiled in earlier exact build.

**Private evidence only until verified.** User asks Dreamcast, and we
have real ARM64 and clean VMU/software ABI proof from prior build;
this new lane adds exact HLE font source and future used-source closure,
not a physical GLES/Adreno or save/menu validation. Source/license,
actual Lite target ABI, graphics lease, audio, save preservation and
owner physical return gates all remain. Do not ship a source archive
containing the discarded old VMU template or old font array; produce a
complete patched corresponding source archive after audit. No public
binary, even if native CI succeeds.

Local tests: original BDF+README extracted and exact hashes matched;
actual pinned font header rewritten and 97-glyph packed payload
verified; shell syntax, YAML manual/private ARM evidence-only contract
and depfile parser with real host compiler pass, missing depfile fails.
Prior actual Bootlin AArch64 core ABI and VMU tests remain a separate
receipt. No new full ARM link run on constrained cloud. Dreamcast-only source transform and ARM64 syntax/predicate fixture passed; full extended ABI awaits CI.
