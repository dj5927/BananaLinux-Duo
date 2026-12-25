# SM7750 offline SA dependency check

Use a trusted SM7750 prototype root, the matching A53 Buildroot output
directory and a directory containing the eight local binary names listed
in sa-deps.json. Only use trusted local ELF inputs. The Lite root and
Lite SDL libraries are not compatible substitutes.

    python3 -B probe-sa.py BASE_ROOT BUILD_OUT BINARIES
    python3 -B stage-sa.py BASE_ROOT BUILD_OUT BINARIES NEW_SCRATCH_DIRECTORY

Requires Python 3.11+, QEMU user mode, readelf and patchelf. Use a scratch
path without spaces. The scripts check architecture, remove build paths
from temporary copies, and query the AArch64 dynamic loader with its cache
disabled. Staging requires an exact dependency list for each engine and
confirms the additional libraries resolve from the engine's own directory.
An interrupted run may leave a partial directory. The loader-only.json
receipt is created only after all checks.

The tested shared prototype needed 16 additional distinct sonames.
ARMSX2 needed six, PPSSPP eleven and Kyuhachi three, with some overlap.
The loader does not exercise late plugins, rendering, BIOS, controls, audio,
timing or display leases. These scratch files are not a rootfs or a release.
The existing model, boot, rights and OTA gates remain in force.
