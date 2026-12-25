# Duo Lite PS2 per-game output size

On the private PSFix18 lineage, open F → 화면 설정 → 전송 해상도 (다음 실행).
The selection takes effect at the next launch. Performance settings still
control the independent internal rendering multiplier. The physical upper
panel stays in its existing portrait mode. Default 640x360 uses 921600 pixel
bytes per frame. Optional 960x540 uses 2073600, a 2.25x transfer cost. Leave
the default for games limited by memory bandwidth or readback time.

The launcher derives one size from the game's exact key and supplies it to
the headless engine, Vulkan publisher and SDL presenter. The memfd is sized
and sealed before either child starts. Reject unknown geometry in the native
components. The outer settings reader ignores invalid values and stale global
overrides. No on-the-fly resizing or new display permissions are required.

## Build from local reviewed sources

Use a disposable private PSFix18 copy with the matching Main.cpp and two
owner headers in ps2/, plus the original async r2 GSHeadlessPresent.cpp and
armsx2-presenter.c in that directory. Keep upstream and local notices.
The source inputs, binary packages and firmware are not included here.

From that private copy use an absolute OUTPUT path to this tools directory.

    sha256sum -c "$OUTPUT/sources.sha256"
    patch -p1 --fuzz=0 < "$OUTPUT/output.patch"
    sha256sum -c "$OUTPUT/result.sha256"
    python3 -B "$OUTPUT/build-output.py" "$PWD" "$BUILDROOT_OUT" "$R2_ARCHIVE" "$NEW_DIR"

The existing trusted Buildroot CMake metadata, compiler and PCH are required.
The script verifies the baseline publisher archive before making a private
copy and rebuilding its frame producer. Verify the linker map and stripped
executable. Install both resulting executables together in the private
owner-gpu-test/armsx2 directory and regenerate their manifest hashes and
sizes. Rebuild the patched BananaFront UI and install both patched Python
files. Rebuild the image and check its extracted binaries against the exact
installed SHA256 values. Different build directories can change the GNU
build ID. Never relax the manifest hash check for that reason.

## Verification

* Copy check-publish.sh, owner-output.h and test-publish.cpp to an empty
  directory. Run bash check-publish.sh PATCHED_GS_CPP ARM64_GXX ROOT there.
  It uses the actual publisher with a mock GPU and real sealed buffers.
* Run test-output.py ROOT using the target Python under QEMU. Run the
  owner-dashboard-check in Korean and English with fresh data directories.
  Confirm ps2_output = 960x540 and ps2_resolution = 1 under the same game
  key. Check each controller mode with ../evdev.
* Confirm the same in-game sequence on Lite hardware, including a second
  launch, a different game and a switch back to 640x360. Compare frame
  pacing and audio under both modes. Host fixtures cannot verify real GPU
  speed, focus or presentation.
