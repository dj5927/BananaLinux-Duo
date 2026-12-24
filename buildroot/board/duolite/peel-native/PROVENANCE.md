# Peel Duo Lite native source qualification (not runtime)
Public source base: dj5927/BananaLinux-Duo 1c2465a41b64fac0fc59fcd425bdd307b8b2cc66
tree 2f075c509dcd877925e9ff0280d78260926eaae4. Developer issue #1 provided
Peel v0.3.1-duolite.2 develop bf680cd8da027f1c22a4ef82d251c5fc6c0ae0ad.
Developer 02-02 issue attachment SHA256
3eeb87a028b4bd6b3575c3f09206a08f104ebacea450e2186afe4827eac42a32 (20,584,047 bytes).
Only its 4,863,551-byte source tar was extracted; SHA256
dd9efe3e2fcd6b2aa554317e571d407fedba1e88ee6a824bcda5ea2bc008ac9b.
The developer's compiled ELF and artwork were not extracted or installed.
The official corresponding-source base, release v0.2.10 asset 902369275,
64,740,221 bytes, SHA256 5a3d09b866f3db5ff977f45cba433994964ba39c40b3e7e1dc040b5208bad4e7,
is the exact input declared by the developer's tools/ci/inputs.lock.
The original Git tag does not contain the full core source, Mesa headers,
Banana UI or Zest base. No guessed reconstructed source.

Actual 1,880 base core source-file hashes plus three frontend hashes passed.
Actual developer ordered common and renderer patches applied to verified
text code (untouched source archive members hashed only, no excluded asset
extraction). Full donor tree.lock matched:
- common c5a9b4799e57a94313d0fb8544c9cc177bb26fac402f2ae620e1212c449a0dee
- GLES ba201b4465caa621fc64981bafcd90bde9c9d14b9eb38226a0436c6a89264ec5
- Vulkan 8b72981b24458311aac07c82dd5eb987a46e41940a657a06ca33745887bdb408

The source-only stage contains selected text source/notices (12,888 files,
190,500,239 bytes), not a full legally qualified source closure. 6,480
archive files are withheld. Developer artwork excluded from the Peel GPL
grant. Original TTF, probe.3dsx, OpenDSP firmware, cheats and pinyin binaries
are not copied. No BIOS/keyblob/game/firmware or protected media. GPL3+ own
code and mixed vendor notices; the old base file named Azahar-GPL-2.0.txt
actually contains GPLv3. Developer supplies actual corrected GPLv2 at
test-device/vulkan/driver/licenses/GPL-2.0.txt, SHA256
8780e78a1a737e127f25a65f6d95269bffd36158dc261114de7859b490bfc5aa.
Exact used-source and corresponding-source/legal closure still require
independent review before publishing a resulting ELF.

The four embedded system replacements match the exact upstream RF
249b6c58e719dddc5a4aad1b5d2d432047e42320 Git blobs. Their actual generator
commit comments (not the stale README) point to B3n30/citra_system_archives:
- NG: 47cdc9394501a61406529e3037763745c9642b23, SHA256 fe040590fa035e2602c9ce25ba3cf6a208fcb72cb9d53945cbc5747610ad4e15.
- Mii: 5e6b5df2f58811b75f62a526f6602732e2ad26db, SHA256 4538bb4964ce4449732adc0bbf0faf69d7c054a0eee6d5f1dafce17bad409ad1.
  Upstream PR10 explicitly authored alternative blank/square/custom database.
- Country: bbe60b5477fc8d7f317d9a82a9f2e6a789af931c, SHA256 bd1c384c9788f99ed2cf9157727820c4c0000f6bbc01843ff8642a32e6f90651.
  PR8 moved a tool; origins of country.json remain unproven.
- Font: 848af476fb2fad4144962dfb2548bd7841f1b72a, SHA256 316a05284c0746bcd1b5623c54ff770f2db736bdb90a592c2eda176e2c3ac6c1.
  Generator rasterizes Montserrat-Regular.otf (OFL) and unifont-10.0.05.ttf
  (GPL2+ font exception) then adds reserved-symbol images; exact font and
  derivative-license/source closure still being reviewed.
Compile-only stage keeps verified Mii/NG sources and omits country/font
fallback rather than inventing data. Owner-installed NCCH archive lookup
remains intact. This missing feature must **not** be mistaken for the
intended production runtime. No firmware runtime marker is installed.

## Target graph and compilation
Pinned Buildroot 2026.02.3 commit 679b9ead7620bbf193620d1ebf56f53c1764d37a.
Isolated Kconfig + show-info verified 58 recursive packages, aarch64
Cortex-A73, Bootlin glibc stable. Mesa Freedreno/Turnip 26.3.1 provides
EGL, GLES and GBM; Vulkan loader present. Direct target providers
libdrm, FreeType, libpng, Zstd, ALSA PCM and Python3; host CMake/Ninja,
Python and pkgconf. Actual compile recipe requires explicit opt-in,
install target/staging/images false, redistributable false until rights
closure. No ordinary rootfs defaults, image or workflow changed.
configure-target-core.py consumes the exact rt11-build-command.json
SHA256 074e6000fa8779205a015add5d8ecbd030a7a9bda40bbd1f7fb16beed89e27d6,
uses real Buildroot toolchain, ARMv8-A tuning, GLES and Vulkan as separate
targets, no Qt/SDL/Cubeb/OpenAL/FFmpeg/keyblob/PGO/LTO, no network fetch,
no RPATH. Frontend command adapter uses target pkgconfig/sysroot, no
Ubuntu host include paths or art/stock binary copy. Actual compiler/ELF
proof still pending; filtered source may require further text-only
vendor build files. No standalone physical build or legal-info success
is inferred from the graph.

## Model and initial data
Lite physical report: developer 0.3.1-duolite.2 generally ran games;
GLES GPU geometry setting can corrupt visuals, alternative setting slows
the game; Vulkan much slower. Native pregame picker fast, in-game menu
opening slow. Not claimed fixed or fully qualified. GLES remains default.
Source patch scopes SSBO reuse ordering to explicit SM6125/Adreno610,
without removing original compute→vertex barrier. Host synthetic GLES
shader/vertex/reuse tested on llvmpipe; actual Adreno behavior unproven.
Menu phase trace includes drain/fonts/alloc/audio/readback/controls/slots/
prepare/paint/copy/commit. XRGB copy optimization matched original pixel
bytes in 48 full-panel host cases, no device timing claim.
Duo/Plus SM7750: separate driver, connector/touch/refresh and permissions;
do not reuse Lite DP-1/runtime binary or admit either model.

Initial user ROM folder /data/roms/3ds. Stable in-game NAND/SDMC under
/data/saves/3ds/azahar/{nand,sdmc}; private mount into native Peel view
under /data/peel-duolite/save/Azahar, shared 3DS lock. No prior system or
save migration assumed. Separate settings, states and GLES/Vulkan caches.
Host mock two-title launch path tested five fresh child PIDs including
Vulkan failure/GLES retry, no actual core saves or device tests. The
future package installed read-only in /usr/lib/banana/peel-duolite;
do not write or auto-update it. Source-only session marker absent.
