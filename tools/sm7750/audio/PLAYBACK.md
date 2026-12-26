# SM7750 playback inventory

Run python3 -B test-playback-plan.py on a Linux host. The test creates a
temporary sysfs tree and supplies synthetic character-device metadata.
It does not open ALSA, run a mixer, load modules or create device nodes.

playback-plan.py is a read-only diagnostic for a trusted Linux environment
with proc-independent sysfs and devtmpfs views. Supply retroid-duo or
retroid-duo-lite-plus. It requires the exact model and ordered compatible
strings, the ELIZA sound node and one ALSA card referring to that node.
An unrelated card can appear first. It compares each device number with
the corresponding ALSA class entry and repeats discovery before returning.

Only controlC*, PCM 0 playback and PCM 1 playback are reported. This is a
snapshot, not permission to expose a control endpoint to the UI. A control
interface can change more than playback settings. Keep it separate from
game clients. Device removal can invalidate any snapshot. A future backend
must recheck identity on actual open and after hotplug.

Lab53 still loads only the GPU feature and leaves the session sound directory
empty. The diagnostic is not installed in that image. sysfs card parentage
and endpoints still require confirmation on both physical models.

The read-only plan also compares filesystem and inode numbers on two passes
over the sound directory and the three endpoints. A symlinked sound directory,
replacement using the same major/minor numbers, and removal between passes
are rejected. A successful snapshot still has a lifetime limited to the check.
It must never substitute for verifying the actual opened device.

Eleven synthetic tests passed on the host and with Lab82 ARM64 Python under
QEMU. No hardware, audio stream or mixer was accessed by these tests.

## Identify the failed step

Run the source tool in the session being checked. Use the matching board ID.

    python3 -B playback-plan.py retroid-duo --diagnose
    python3 -B playback-plan.py retroid-duo-lite-plus --diagnose

* `registration` means the board or sysfs card and playback inventory could
  not be verified, including removal during the check. Inspect the reason
  before attributing it to a driver.
* `visibility` means discovery succeeded but the current session could not
  verify the sound directory and all three expected nodes. The restricted
  game session can intentionally hide the control interface.
* `nodes-matched` means the snapshot passed. It makes no claim about open
  permissions, DSP startup, mixer state, speaker calibration or audible output.

Failures return exit status 1. Default output is unchanged. Lab89 does not
install this diagnostic. The 15 host and ARM64 tests use synthetic metadata.
