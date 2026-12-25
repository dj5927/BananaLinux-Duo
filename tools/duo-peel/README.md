# Duo Lite Peel Alpha 04

Source provenance is [issue 1](https://github.com/dj5927/BananaLinux-Duo/issues/1),
developer ievy3, Alpha 04, v0.3.1-duolite.4. The earlier review branch identifies
Alpha 02 in its provenance. The development build uses the source supplied in
[part 2](https://github.com/user-attachments/files/36827938/Peel-DuoLite-Alpha-04-02.zip)
and [the locked source base](https://github.com/ievy3/Peel-3DS/releases/download/v0.2.10/Peel-3DS-v0.2.10-source.tar.gz).
No prebuilt app from the issue is installed. The package is local only.
The build retains the developer's original license notices. See the developer
source LICENSE and THIRD_PARTY.md before distribution.

On a Linux builder use an unprivileged account, the Lite Buildroot host tree
with its matching AArch64 sysroot, host CMake, Ninja, QEMU user, EGL and
GLESv2 software drivers, C/C++ compilers, Python 3, patch, curl and unzip.
Use a fresh directory on a Linux filesystem. The developer's inputs-only
script fetches pinned display source and checks its digests.

    bash build.sh PART2 BASE_TAR BUILDROOT_HOST EXTRACTED_LITE_ROOT NEW_DIRECTORY
    python3 -B test-bridge.py
    python3 -B test-launch.py NEW_DIRECTORY/app
    python3 -B stage.py NEW_DIRECTORY/peel-duolite --local-build NEW_DIRECTORY/local.zip

Stage into a fresh offline tree. The expected immutable location is
/usr/lib/banana/peel-duolite. The matching BananaFront entry point is
/usr/libexec/banana/peel-3ds. It accepts library or direct plus one absolute
title path. Use both displays, no parent lease. Require exact Duo Lite board
and ordered compatible bytes. Use system Mesa with the Alpha 04 GLES path
and an optional Vulkan path. Keep per-game settings and saves in
/data/peel-duolite, separate from the older RG DS installation. The settings
adapter switches schemas only for this exact installed build.

The headless launcher fixture exercises actual shell settings parsing with
a temporary fake display process. ARM probes exercise core startup and
homebrew video. Host llvmpipe checks are independent of Adreno performance.
None of these measure physical input latency, audible output, commercial game
rendering, wireless behavior or reliable SD recovery. Do not distribute the
development package as an OTA or install it over another system.
