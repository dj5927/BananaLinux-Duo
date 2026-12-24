# Flycast2021 exact notice / Beta1 ABI follow-up

Run 51418407363, job158880358623, head2f0415231355076c0dfdc1760315715037b1bf23,
artifact 17697278962 ZIP 63407 bytes SHA256
e9d1b4dc628570a0104a66c80137866b2234d6c1dde6e01b847af689dcf3c25f.
All 720 manifest source hashes correspond to the independently cached
source (715) or the five exact transformed files (5). No stale build.
Archive contains evidence only; recorded ELF hash
627728f4973881bb71edbb5b19878368b67509b7c37e1c967b06e204fb9d14d7.
Not an admitted binary.

## Exact component ancestry

* GLM 0.9.9.5 official tag d162eee, source archive
  https://codeload.github.com/g-truc/glm/tar.gz/refs/tags/0.9.9.5 SHA256
  5e33b6131cea6a904339734b015110d4342b7dc02d995164fdb86332d28a5aa4.
  Every one of 145 actually included GLM headers matches byte-for-byte
  after LF to CRLF conversion only. The exact tag manual grants MIT as
  an alternative; preserve full MIT notice from that tag in legal-info.
* CDI parser is demonstrably based on CDIrip rather than unattributed
  generic code. Earliest Reicast import 1c16baeb0eae1bfc31d83ed78cb78d37f11184df
  `newdc/deps/chdpsr/cdipsr.cpp`, renamed by 7ef9de3c... and integrated
  with coreio by 3ca3b1220d379aa27792be769be6527265d1f5e4. Compare initial
  parser to historical CDIrip cdi.c at
  https://github.com/jozip/cdirip/tree/97dd0a9b1861638b39ea87a56fa0c8725db9d7c8
  (historical source with Debian author notice): normalized non-comment
  non-whitespace content ratio 96.768%, same ask_type and CDI_init
  functions. Actual Debian copyright explicitly credits DeXT/Lawrence
  Williams, GPL version 2 only. Preserve that original attribution and
  root GPLv2 full text; cannot describe this whole binary as exclusively
  GPL-2.0-or-later. Subsequent fork changes remain part of corresponding
  source; no source regeneration or binary import necessary.
* Coreio first upstream addition by project contributor Stefanos Mitsis,
  https://github.com/flyinghead/flycast/commit/8194c1e24afa66dd54f071a06550e928e6c1e9c2,
  then network/CDI integration commit above; later upstream libretro VFS
  integration 16345dfdd06bffc0c77a2414fc209899a75758a0. Project root GPL
  applies to this in-project author contribution; no independent
  third-party notice or copied external code established from history.
  Preserve author attribution and full modified source; this is
  ancestry evidence, not blanket warranty for unrelated files.
* SHA1 Nettle LGPL-2.1-or-later and MAME-derived Naomi metadata
  LGPL-2.1-or-later: existing source headers explicitly state terms.
  Include full LGPL-2.1 text, exact source and applicable source/relink
  rights rather than omit LGPL components from provisional inventory.

## Numeric hardware tables

32768 SH4 sine words packed little-endian equal all 131072 bytes of
original nullDC developer skmp's archived repository
https://github.com/skmp/nullDC-v1/tree/1611c3cf0aa2755611455aa7a02b4f62babee7bd,
nulldc/WorkDir/data/fsca-table.bin, SHA256
da5ed930c0102e1aa7c7f77a79697f16c52e52de68996b80d55b9192bb4bb26a.
Developer's contemporaneous hardware note
https://skmp.dev/projects/nulldc/bugs-and-fixes/ describes measuring
SH4 FSCA sine response to avoid rendering inaccuracies. This exact
mathematical response table is not a game or BIOS; retain existing
data and source attribution. No replacement with approximate sin().
The original code imports table since 1c16baeb... Reicast project import.
The original table archive itself is not distributed by this patch.

The 4096-byte modem power-on DSP RAM table exactly matches its original
GPL-bearing introduction by Flyinghead:
https://github.com/flyinghead/flycast/commit/e3d99541d6f21bb94cf6977f5409a0ea0e7ccc4e,
raw table SHA256 9a49fb4915211a82d4864a8fcc3d331d83610a17caecf261dddf3f7e16f8caa1.
Commit describes modem/PPP support but does not disclose how data was
obtained; code-level licensing is not proof of independent origin of
possible firmware-like reset contents. This is the remaining embedded
data provenance blocker; do not zero it or bypass hardware emulation
without verified equivalent and real correctness tests.

## Actual Beta1 symbol-provider closure

Official private Beta1 workflow 51404143497, verified root SHA
cbdf962e35f4cbfb9f62169d0a2b1d87ef716568a9ece857e7e13134ff6d16ab.
Independent actual Beta1 core-smoke receipt supplied the five provider
hashes below. Each is byte-identical to previously extracted actual
Alpha3 target library; checked SHA256 and *defined* ELF version nodes:

* libstdc++.so.6.0.33 2a05d1e36b467c36820bf3cac72bce5d586e10704126d81ad338937e235f96a4: all 13 CI requirements present, GLIBCXX_3.4.32 and .33.
* libc.so.6 3bc4c3a49aaa9e2d3cc7dadc5a4452d4200612ce7df54a1cc740ddcccf337750: all 5 requirements, including GLIBC_2.38.
* libm.so.6 8823081763685deba3fc6897095e16c2f9326104aa555ac8726f12a9daee230f: all 4 requirements.
* libgcc_s.so.1 f9147d0d880d6de7231f5f9160f3f610e0cacbf6d02f50c61ed127a86fec6c3a: GCC_3.0.
* ld-linux-aarch64.so.1 2850f8e0673886effa11dc19cd80e8c87d08e078da68b226cb08d79781758f88: GLIBC_2.17.

All 24 required version definitions present, not actual target candidate
ELF dlopen. GLESv2.so.2 is unversioned in the CI ELF need table; actual
GLES/Adreno native context, lower owner, menu, save data, suspend and
exit remain unqualified. Deploy only via pinned Lite Buildroot package
native toolchain and staging sysroot if admissible; do not import Ubuntu
ELF. License inventory still provisional; modem table provenance and
whole runtime/corresponding-source legal bundle remain; no registry,
defconfig, owner marker, actual image or distribution changes.
