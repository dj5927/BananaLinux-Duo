# Shared SM7750 data experiment

Lab29 uses the private shared MBR stamp, the existing three partitions,
a fourth type 07 partition at sector 7319552 with 4194304 sectors, and
33 zero sectors at the end. This differs from the earlier single-model
regular image contract. The public single-model validation remains unchanged.
The fourth partition is fixed at 2 GiB. There is no expansion, formatting,
repair or migration code in the running experiment.

The local build uses the 7.2.6 exFAT module in the verified root. The A and
B sessions both require a separate exFAT mount at /data. The parent checks
the external SD path, partition map, disk sequence and partition identifiers
before mounting. The data-region helper compares both boot copies with a
separately checked reference and the whole-disk view. PercentInUse can
change. Dirty flags, other changes and short reads cause refusal. The
session checks the mount device number, mode, owner and restrictions.
An invalid mount does not silently switch to volatile saves.

Use an ordinary, known clean p4 image for the in-memory region tests. The
image verifier takes an independently supplied raw SHA-256 and the path to
the repository's trusted owner-data-contract.py. No device is needed.

    cc -O2 -Wall -Wextra -Werror test-region.c -o test-region
    ./test-region data.exfat
    python3 -B test-data-mount.py
    python3 -B verify-data-image.py IMAGE.img.gz RAW_SHA256 PATH_TO_CONTRACT

Tests covered both ARM64 and host checks and a temporary exFAT loop mount
on Linux. UID 1000 wrote and renamed a synthetic save with Korean names.
A second mount returned the same bytes. The target fsck.exfat read-only
check passed. These tests do not validate module insertion on the handheld,
shutdown during a write, physical SD boot, system updates or actual game
saves. The test image retains the muted session and restricted core list.
The shared diagnostic image and private early boot code are not distributed.
