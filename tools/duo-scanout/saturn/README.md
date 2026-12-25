# Lite Pirry native-resolution readback

Development source delta against the private Lite Pirry owner build
and its NEON SDL2 offscreen backend, after the original scanout changes.
The Pirry window patch follows the upstream GPL-2.0-or-later license.
The SDL2 patch and pixel helper follow the SDL2 zlib license.

Keep the logical 1920x1080 display, actual 1080x1920 DSI-1 lease,
270-degree orientation and exact CRTC completion checks. For the original
Saturn resolution (Pirry enum 3) create a 960x540 EGL surface. The
readback request then covers 2,073,600 bytes per frame instead of
8,294,400. Rotate and double each pixel along both axes using ARM NEON
before drawing the volume HUD at panel resolution. This reduces output
detail for high-resolution overlays. The 2x and 4x internal rendering
options retain the large surface. No changes to DuckStation, Lite lower
display, or SM7750 builds are needed.

Apply saturn-window.patch at the Pirry source root and saturn-sdl.patch
at the private SDL2 source root using patch -p1 --fuzz=0. Put saturn-2x.h
beside duolite-neon.h in src/video/dummy. Build both together and verify
their actual dependencies and hashes before composing a local test image.

Compile test-saturn.c for ARM64 with -O3 and -I.. and run with the
target loader. It compares all output and row padding to a scalar reference.
For the option path test, compile profile.cpp with the same flags and
Preference.cpp.o as Pirry to profile-arm. From that directory run
python3 -B test-profile.py EXTRACTED_ROOT. It exercises the target
launcher helpers under host Python and the original ARM64 preference
reader under QEMU. It never opens a ROM or writes to the supplied root.

For actual performance use report.py in the parent directory on separate
logs for the same scene, emulator settings and clock profile. A difference
in requested GL bytes does not predict FPS, driver synchronization, audio
quality or input response. No hardware or release qualification is implied.
