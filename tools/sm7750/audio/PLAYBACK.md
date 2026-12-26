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

### Lab101 playback descriptor checks

The Lab101 read-only audit found 29 audio/PAS module paths and 19 firmware
paths per model. Only GPU was active. Both DTB topology tests and the virtual
ELIZA UCM speaker/headphone check passed. The boot device scan still creates
an empty sound directory and the session uses muted ALSA.

Use playback_node(root, profile, route) in a trusted service with an existing
devtmpfs tree. Only speaker and headphones are accepted. Within the context,
the first value is an O_PATH reference for identity, and the second is a
function to check the actual PCM device descriptor before playback. A mixer,
capture, USB card, replaced directory or different PCM inode must not be used.
Keep both descriptors under service ownership. On a device change, stop
using the stream and resolve the card again. The check is point-in-time.

The Linux host and Lab101 ARM64 Python under QEMU each passed 17 tests.
Tests use real file descriptors with synthetic sysfs and character device
metadata. No amplifier, PCM stream, gain or boot policy is changed here.

## Route and volume check 108

The private service can use playback_config(root, profile, route) in place
of playback_node. It yields server-only ALSA config text, a pinned identity
and a validation callback. The matching ELIZA card index comes from sysfs.
The speaker uses playback device 0 and headphones use device 1. Keep the
context alive until the private server has completely exited. The client
must still use the private PipeWire socket. No control or capture interface
is added to its environment.

Inside the context, after the isolated server has opened its selected PCM
while muted, call guarded.open_level(child, pinned, validate, invoke, retire).
The child is the supervisor's own live Popen instance. Supply an invoke
function targeting one verified sink, and a retire callback that stops the
session. Always reap the server before selecting another route. Ask for
command('get') on jack and device notifications and during health checks.
The function checks a snapshot before and after control operations. It
cannot prevent a device change between two checks. On failure it attempts
mute and retires that session. It cannot guarantee a failed mixer obeys mute.

Run the host tests from the audio directory. The process tests spawn their
own cat children with temporary file descriptors. The device inventory and
gain tests also run under the shared root's ARM64 Python.

    python3 -B test-playback-plan.py
    python3 -B graph/test-level.py
    python3 -B graph/test-guarded.py

Compile the numeric configuration test using the shared Buildroot compiler.
It parses settings and never opens a device. Card 2 is the synthetic ELIZA
card in the inventory tests, with a different device already at card 0.

    "$CC" -O2 -Wall -Werror graph/test-route-config.c -lasound -o config
    for n in 0 1; do
        qemu-aarch64 -L "$ROOT" ./config "pcm.!default { type hw card 2 device $n }" 2 "$n"
    done

Use the graph test's probe executable and aligned 960-frame config from
the shared build in a disposable working directory. GRAPH points to the
absolute graph source directory. The file sink is used for the whole run.

    python3 -B "$GRAPH/graph.py" "$ROOT" "$ROOT/usr/lib/banana/sm-audio-test" aligned --prime --gain --continuous --guard-writer --require-clean

No actual sound devices are opened by these tests. The shared boot path
remains muted. This change does not configure the board mixer, implement
jack monitoring or qualify either model for physical playback.
