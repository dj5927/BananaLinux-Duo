# BananaFront Duo family — first SD milestone

Work on front/duo-family-20261225 separately from parallel development. Start at
Duo d8d646c. Keep the immutable RG DS .41 reference and compare subsequent
dj5927/BananaLinux changes separately (observed 68c50cf057f88a7c596839e26c0acea32e3a907c).

## Acceptance criteria

- Preserve Korean, launcher and save semantics, BananaFront, touch dashboard,
  F-key settings and all standalone and RetroArch routes from RG DS / RG DS Plus.
  Test the command effect in each engine, including resume and clean exit.
- Profile first audible cue, home navigation, game start and return from cold
  boot and after idle. Compare cold and warm frames, audio underruns, GPU
  renderer, frame times and speed against the appropriate donor on each device.
- Produce and read back flashable external SD full images for Lite, Duo Lite
  Plus and Duo. Each needs a tested recovery path and model-bound OTA from
  that first installation. Verify rollback under interrupted writes and boot
  failure, saves, signed metadata, checksums and update isolation before
  GitHub publication. Preserve internal storage, other branches and feeds.

## Board-specific work

See DUO-FAMILY.md and DUOLITE-PORTING.md. ROCKNIX SM6115 device tree at
21d9dc6759cc3016c2e2e7244574c0e6a5a6bcd8 is the Lite reference. Armada
06a11dbedea8aca87e6c0dcffb47e7b006bdba91 system_files/usr/lib/armada/devices/
retroid-pocket-duo{,-lite-plus}.conf specifies DSI-1 and linear DSI-2.
Backlight names differ (ae94000.dsi.0 / ae96000.dsi.0 versus backlight-top /
backlight-bottom). Never apply the Lite DP-1 lease policy to these displays.

Menu PCM priming now uses the two canonical SM7750 board markers as well as
duolite. Lite-only display scheduling remains isolated. Opt into detailed
traces with BANANA_DUO_AUDIO_TRACE=1 and BANANA_DUO_DISPLAY_TRACE=1.
Host fixtures do not measure device latency. Native SM7750 launch is still
blocked in this public tree pending working ownership adapters.

## Inventory and remaining gaps

Run python3 tools/duo-image-inventory.py RGDS_SYSTEMS_CONF IMAGE --offset BYTES
with the verified SquashFS start. This compares default sections and paths.
It cannot qualify executable permissions, alternate choices, dynamic routes,
firmware rights, hardware operation or OTA. The baseline for the following inventory is
dj5927/BananaLinux v0.8.0.41 (c7fbeb2a728c99e79fb744cd1265351296e4b0c4),
41 sections. The Lite beta8 root contained 15 core filenames and lacked
14 sections (3ds_native, c64, dodakvarter, dos, easycast033, gameandwatch,
mkxp, msx, n3ds, n64, pico-8, rocknixdsstore, scummvm, zxspectrum).
The shared SM7750 prototype contained 14 core filenames and lacked those
plus dreamcast, easyrpg, fbneo, nds, psp and saturn. Sections include apps.
These counts do not describe beta10 or prove game compatibility. The shared
prototype has one root and cannot be used as an A/B release. See
SM7750-OTA-ADMISSION.md. No release qualification is claimed.

## Lite beta7 measurements before P1

For an offline log, use python3 tools/duo-audio-report.py < banana-ui.log.
The report omits unrelated log data. ALSA accepted_ms is a software timestamp.
Measure speaker output independently. Capture steady frame times separately
from the kernel GPU frequency.

On the tested beta7 Lite, a Saturn session reported Freedreno FD610 GLES 3.2.
The GPU moved from powersave at 320 MHz into simple_ondemand, reaching
950 MHz and returning to powersave after exit. This rules out a permanent
320 MHz cap in that session. It does not verify emulation speed.
Two recorded game launches had 1875.7 and 1729.3 ms of residual PCM wait.
The last recorded close took 1484 ms and the post-game prime setup 700 ms.
Do not reduce the close deadline and allow concurrent direct PCM owners.

The local beta7 UI is newer than the public main snapshot. It already has
capability acknowledgements for selected save/load/fast and Saturn FPS
actions. Preserve those. A local display page can operate without falsely
advertising a native emulator settings or save command. Private development
images, identities and device logs are excluded from this branch.

## Independent Lite integration checks (2026-12-26)

The local P9 external SD build passed GPT and slot readback, 21 core ABI
probes and two Peel frontend probes. The comparison with the .41 reference
has 38 common sections plus PS2. Missing sections are 3ds_native,
easycast033 and mkxp. The n3ds route launches Peel separately. An existing
command path does not prove that a game runs at full speed.

In the development UI, tapping F opens the bottom menu. The former
shortcut-only path dropped D-pad presses on release of F. The new page
navigation shares the touch actions and skips unavailable rows. The ARM64
fixture navigated PS2 settings using synthetic key events and produced 35
frames per language for six engines. Readback matched both sets of frames.
Both saved PS2 fixtures reached the native ARM profile serializer. This
does not measure input isolation, GPU throughput or audio latency on hardware.

Keep the external Lite A/B updater inactive until boot, recovery, model,
ownership and release checks pass. The SM7750 prototype does not yet provide
the same slot contract. Do not flash a Lite image on either SM7750 model.
