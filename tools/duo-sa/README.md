# Lite standalone support

These helpers target the independent Duo Lite BananaFront experiment.
They do not enable any emulator, release, OTA feed or display owner by themselves.
Install only alongside a matching UI and board-specific launcher. Keep Python
modules beside the launcher in /usr/libexec/banana. The Game & Watch route
requires the patched MAME hh_sm510 executable, controller profile, live upper
display lease, parent command FIFO and matching BananaFront status protocol.

The frontend header supplies per-title option definitions. Python reads only
recognized choices and creates session settings. The PPSSPP profile remains
unchanged. Report menu capability only after the MAME child catches SIGUSR1.
A successful status report is not evidence of a displayed frame or real audio.

Run python3 -B test-profile.py and python3 -B test-status.py on Linux.
Use python3 -B ../duo-scanout/verify-lite.py ROOT --extended on an extracted
development image to verify the launcher and package dependencies.

Provenance for the Game & Watch launcher is the RG DS run-gw script from
dj5927/BananaLinux c7fbeb2a728c99e79fb744cd1265351296e4b0c4. The modified
launcher is scoped to Lite. The separate MAME and ScummVM packages keep their
source licenses and use the fork's patches. No game, firmware or artwork is
provided here.

The Lite PS2 panel uses the BananaFront per-title key. Internal resolution
cycles through Auto, 1x, 1.5x and 2x. EE rate allows Auto, 0, -1 and -2.
EE skip allows Auto, 0 and 1. Turbo speed allows Auto, 1.5x and 2x.
The clock preset applies immediately. These four settings apply on launch.
Resolution changes internal GS rendering only. They do not change the
presenter size or the physical panel mode. Auto removes the UI override.
The development launcher and emulator are separate local build inputs.
