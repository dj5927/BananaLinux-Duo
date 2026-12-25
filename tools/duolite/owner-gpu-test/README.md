# Private owner GPU standalone diagnostic (Duo Lite)
This directory is deliberately outside the Buildroot package patch directories.
No normal image, public workflow, stable shelf, OTA, SM7750 support, or
redistribution is admitted here. Apply the patches only in a separate owner
test build after exact source/rights review.

## PPSSPP 2.0.2 (native SDL3 / GLES3)
- SDL 3.4.10: patch a single KMSDRM translation unit. The environment must
  explicitly request `duolite-gles-v1`. Never scan/open the primary card
  when that mode is requested, including invalid requests. Verify Linux
  GET_LEASE object membership, exactly one connector and CRTC, DSI-1 with
  1080x1920 mode, then duplicate the inherited lease. Skip DRM master
  operations and VT takeover; refuse Vulkan WSI. Apply also
  `patches/sdl3-owner-rejected-legacy-flip.patch` in the same private
  SDL build to retain the last accepted front and stop on a refused legacy
  flip. Normal SDL paths unchanged.
- PPSSPP commit facf1f401c5fe1cf56c66463352c80ec1f2f7419: apply the patch
  **after** existing Buildroot patches, followed by
  `patches/ppsspp-owner-exit-diagnostics.patch` for the owner diagnostic
  exit-reason logging and fatal presentation latch. Build only the independent private
  candidate with `-DBANANA_OWNER_GPU_SA_PRIVATE_TEST=1` on SDLMain.cpp and
  SDLGLGraphicsContext.cpp. The prior development-install guard remains
  inert without the macro. Private macro requires exact owner marker,
  root-owned ephemeral session, SDL library under the private path, and
  successful leased SDL video initialization before config/ROM/audio.
  No Vulkan fallback or self-restart.
- Logical 1920x1080 GLES3 default FBO, actual 1080x1920 portrait window.
  Final textured triangle uses (u,v)=(physical GL y, 1-physical GL x),
  matching Banana's 270-degree panel scanout. Restore touched GL state.
  Refuse wrong geometry or incomplete FBO. First successful SDL swap
  signals SDL swap readiness, not gameplay. Physical orientation, actual rendering, performance,
  pad, audio and exit remain hardware tests.
- Controller-only trial: no panel touch consumes or F-menu save/load support
  is advertised. The supervisor accepts menu QUIT, requests normal native
  teardown, then terminates and kills a stuck child after bounded waits.
  Legacy PSP saves stay untouched; use isolated external data memstick.
- Install only in a separately composed owner-local image with the unchanged
  owner-local OTA hold. Copy the actual candidate library under
  `/usr/lib/banana/owner-gpu-test/libSDL3.so.0` (do not replace base SDL).
  `run-owner-ppsspp` is installed in `/usr/libexec/banana/`. The separate
  marker `/etc/banana/owner-gpu-test` must contain exactly
  `duolite-owner-gpu-test-v1` and LF, root-owned nonwritable-by-others.
  The exact private component manifest accompanies it. No asset bundle
  belongs in this source branch.

The tested targeted build used the exact sealed Buildroot source and SDK,
compiled just the changed SDL3 and PPSSPP source translation units to new
paths with the original CMake flags and private macro, and linked against
the remaining existing read-only exact object/static-library/dependency set.
No original build, target, sysroot, or prior image was modified. Use
`patch --dry-run --fuzz=0` before applying a patch to a new scratch copy.
Run `test-lease.py PATCHED_SDL_KMSDRMVIDEO_C` to test the actual extracted
lease predicate and rotation corners on a host compiler. On device use
only a separate expendable external SD, user-owned ROMs; never write an
internal disk or claim public runtime qualification.

## ARMSX2 direct-ROM owner diagnostic
- Exact selected source commit 28dba6071d25398032d830eda9ce3f675ac0e645.
  The existing bare-KMS SDL frontend uses VulkanDirect (VK_KHR_display),
  not the SDL KMS window, so changing SDL alone cannot make it lease-safe.
  Apply the owner patch only after the existing source/link-only patches,
  and compile Main.cpp and GSHeadlessPresent.cpp with
  `-DBANANA_OWNER_ARMSX2_PRIVATE_TEST=1`. Normal guard stays false.
- Private frontend requires exact marker, no inherited DRM lease, exact
  sealed-size anonymous frame memfd, and exact `--headless 640x360 ROM`.
  No direct WSI path in this profile. Vulkan rendering is surfaceless
  against explicit Lite Turnip ICD; PINE, achievements, LSFG, selected
  driver packs, standalone game-picker and legacy save migrations are
  not admitted. SDL ALSA audio and standard SDL-0 pad bindings are
  configured, but actual audio/input need physical test.
- Existing headless GS backbuffer is read only at most every 50ms, into
  a fixed 640x360 RGBA mailbox. A separate C SDL3 presenter alone receives
  the top lease, checks the exact private library and immutable marker,
  copies only coherent seqlock frames, rotates the actual upper output
  270 degrees, and signals the first successful SDL present.
  This is a **bounded diagnostic bridge**, not full-speed native direct
  presentation. Mailbox rate is not emulation FPS or speed.
- The exact selected source archive already contains shader text only.
  The direct-ROM trial uses those exact shader files and the existing
  PPSSPP Roboto Condensed Regular font (same OFL 1.1 license, exact
  copyright and notice from the ARMSX2 reviewed third-party license).
  The filename and provenance stay explicit; no full ARMSX2 GUI
  resource completeness claim, no missing BIOS/game/LSFG asset fetch.
  The owner supplies BIOS already on external data, /data/bios/ps2.
  ROM path must be already on /data/roms/ps2.
- Install the native owner-only engine and presenter to the private
  owner-gpu-test/armsx2 directory and `run-owner-armsx2` to libexec.
  Its exact component manifest binds the same private SDL and font
  from the PSP candidate, so both private overlays must be composed
  together. No replacement of original inert engine or normal SDL.
  Keep owner-local OTA hold and isolated external PS2 memory cards/states.
  The menu must supply exact owner top lease/FIFO and QUIT-only control.
- Targeted build: cross-compile just the two changed units using the
  existing exact Clang17 flags and macro into scratch; copy the original
  static archive to scratch, replace the single exact GS object member,
  ranlib, then relink using original read-only dependencies and scratch
  Main object. Compile presenter using the original target SDK and SDL3.
  Host `test-mailbox.c` validates sealed-size and coherent frame publication
  under concurrent writer/reader. No emulated or physical game proof.
