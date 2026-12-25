# SM7750 GBADS static mGBA source-witness CMake policy correction

The isolated A53 named compile stopped configuring pinned mGBA
`143adf5aa2a60c6036810b0cd72445e13d74b0e6`, with its intentionally vendored
private static zlib1.2.12. This is not a missing system zlib dependency.
The existing package disables CMake system ZLIB and PkgConfig detection,
sets USE_ZLIB and USE_LZMA, then builds `mgba zlibstatic`. Preserve that
exact selection. The pinned host CMake4.2.3 no longer accepts a policy
version below 3.5, while this vendor's CMakeLists starts at 2.4.4.

Only the exact vendor file is corrected from 2.4.4 to 2.4.4...3.5. The
range preserves the older minimum while selecting the smallest supported
policy range; the containing mGBA project itself requires CMake3.12.
No global CMake policy flag, dependency fallback, code edit, or change in
the selected mGBA/zlib ABI/targets. The change runs only for the dedicated
SM source-only witness; Lite selection is untouched. The exact archive
SHA256 is 32d73531d0fe743cfb27c0e11fb4869d495f6fd6a0162353fb73e29c26af64a7.
Input vendor file SHA256
196e9e8c4902d8ac00265469f6bf4a3b0ca4ece44315ece4e8488820461e20f0;
sole policy line output SHA256
b88150a07295f8ce517106007f43b299a5a0bbbcaa2c771449a06090ed72a0e8.
The source hook refuses any foreign or already modified file.

The same SM source witness now declares exact existing vendor notices:
inih New BSD, zlib1.2.12 README and header, LZMA SDK 19 selected public-domain
translation units and their interface/version header. The 19 LZMA units
are exactly the CMake USE_LZMA list, each first copyright notice asserts
public domain; Ppmd7 also credits Dmitry Shkarin's public-domain code.
No new archive/source revision. License hashes match the exact pinned
archive bytes; all other graph packages remain unchanged. These notices
do not confer public rights for other selected engines/materials.

This source patch/test is not a compile result, lock, permission, runtime,
image or OTA admission. New exact source plan and actual legal receipt
are required before independently approved compile retry; any prior
completed binaries retain their original source/terminal evidence.

The source-only regression test uses solely the already pinned existing
mGBA source archive; it writes temporary fixture copies, never build
output, device, or target:
`python3 -B test-fix-sm7750-vendored-zlib-cmake.py /path/to/exact/archive.tar.gz`.
