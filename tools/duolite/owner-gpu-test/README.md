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
  operations and VT takeover; refuse Vulkan WSI. Normal SDL paths unchanged.
- PPSSPP commit facf1f401c5fe1cf56c66463352c80ec1f2f7419: apply the patch
  **after** existing Buildroot patches. Build only the independent private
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
  signals readiness. Physical orientation, actual rendering, performance,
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
