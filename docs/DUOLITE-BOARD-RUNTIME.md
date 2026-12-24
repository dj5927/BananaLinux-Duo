# Duo Lite board-runtime seam (RG DS .41 base)

The common launcher, game/save and suspend code remain the RG DS .41 versions.
This is a source-only board adapter, selected by the exact
`/etc/banana/board = duolite` file content. An absent or RG DS board continues
through the existing path; there is no additional frontend or input remap.

## Paired board dependencies

- The SM6125 Duo DT, its fan-floor and optional motor kernel patches, both
  Qualcomm UCM profile files and the sm4250 card alias. Retain ALSA UCM config
  license notices and use the pinned Buildroot `alsa-ucm-conf` package.
- `alsaucm` and `amixer`; writable `/var/lib/alsa` mapped to
  `/run/banana/alsa` for this immutable image. The Duo codec-related firmware,
  support services and board defaults are built in the separate board layer;
  no RK817 mixer restore or common raw eMMC install path belongs in that layer.
- Physical status LED `rgb:status`, power supply `battery`, backlights
  `backlight` / `serial0-0`, optional `aw86927-haptics` rumble attribute
  and a kernel-managed fan exposing `pwm1_floor`.

Duo uses one ALSA card, not the RG DS Plus two-card model: PCM0 speakers, PCM1
wired headphones, and PCM2 mono capture at 48 kHz. Startup probes until the
named board card arrives. A serialized, bounded UCM helper mutes speakers and
restores the appropriate remembered safe gains before selecting an output.
The daemon publishes only the latest successful hardware route. While setup
or a retry is in flight, new clients may see a safe temporary null route;
no repeated re-open is sent to an existing game for that temporary state.
The Bluetooth hold state uses a real PCM clock with speaker output muted.
The regular RetroArch audio reload command follows a successfully committed
route. This neither changes game menu command protocols nor imports the old UI.

Duo speaker and headphone percentage records are separate, and quieting a
game for sleep-powered shutdown does not save 0% as the next boot's volume.
Fan profiles write the floor only; the kernel remains responsible for
emergency throttling and cooling. The optional motor never gates input.

## Provenance and tests

- Hardware behavior and control names sourced from the existing Duo snapshot
  `dj5927/bananaos_duo@75082d42dae3904f8335be9c1d5361359cce4e85`, itself using
  `ROCKNIX/distribution@21d9dc6759cc3016c2e2e7244574c0e6a5a6bcd8`.
  The volume curves and utility contract originate in the MIT-licensed
  BananaLinux lineage. No new driver, binary firmware, or proprietary artwork.
- Run `sh system/bananad/tests/duolite-hardware-test.sh` for fixture-only
  tests: delayed card, blocked/failed/stale UCM, 3 PCM mappings, fan/rumble
  policy, per-output volume and nonpersistent temporary mute.
- Actual speaker/mic sound, power consumption, fan and lid/wake timing still
  require the Duo on an external test SD. No kernel or physical behavior is
  implied by these source, host and fake-device checks.
