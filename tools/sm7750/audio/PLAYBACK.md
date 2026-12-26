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
