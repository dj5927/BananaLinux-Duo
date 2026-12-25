# Duo Lite 0.8.0.41-beta6 recovery source delta

This is a source-only review branch, **not a firmware release or a public OTA**. It records the verified local recovery changes as an exact patch.

- Local source base: `66597320ba1ae63828cc9bba431899cb12553100`
- Local tested source head: `bf5cd64b4703c40e429573b70522280675a62003`
- Patch SHA-256: `693d63e7cf8103ee44a929b0886acf9494b02521132ba8955dc1f3eceea3eca0`
- The patch is intended for that exact local source base, not an unconditional application to public main. The complete corresponding source snapshot and build evidence are preserved with the owner locally.

Changes: capability-checked SA dashboard, real guarded DuckStation and ARMSX2 save/load/fast controls, asynchronous ARMSX2 frame delivery, Saturn affinity and FPS controls, Flycast scheduler fix, fresh-card FBNeo/PCE profile preparation, PS2 BIOS folder generation, deferred playstats save, and hiding the developer-only Qt diagnostic. Native ARM64 link tests and host fixtures passed; actual device runtime performance, remaining SA settings, FBNeo dual display, and GLcore/Vulkan orientation still need qualification.

This directory contains only source changes, following the parent project and relevant upstream licenses. No firmware image, ROM, BIOS, private signing key, owner-identity data, proprietary engine or private update package is included. Keep copyright and license notices from the existing project and upstream sources.
