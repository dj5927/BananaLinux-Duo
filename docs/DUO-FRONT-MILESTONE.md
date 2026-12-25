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
firmware rights, hardware operation or OTA. The Lite beta8 root contained 15
core filenames, and the shared SM7750 prototype contained 14. Both lacked
c64, dodakvarter, gameandwatch, n64, pico-8, rocknixdsstore and zxspectrum
sections from the observed reference. SM7750 also lacked nds. The shared
prototype has one root and cannot be used as an A/B release. See
SM7750-OTA-ADMISSION.md. No release qualification is claimed.
