# Duo Lite private retained PCM test

## Beta5 owner-local correction: shared dmix transport retired

Physical Beta3 feedback found Home menu silent while NDS gameplay and its
in-game menu audio remained audible. The Home log showed accepted local
writes, a RUNNING shared PCM, and repeated zero-ms close/reopen sequences;
"accepted" was not evidence of speaker output. NDS is an exclusive direct
guest and never uses the shared Home anchor.

The exact pinned ALSA dmix mixer advances its private slave application
pointer, not the kernel PCM control pointer. The Lite Q6ASM driver queues DSP
playback periods from the actual kernel appl_ptr in q6asm_dai_ack. The kernel
free-running silence path also deliberately does not advance appl_ptr. Thus a
locally accepted dmix write and RUNNING alone cannot prove DSP progress.
The source fixture system/tests/duolite-dmix-q6asm-stall-test.py executes the
pinned mixer, PCM pointer apply and Q6ASM ack functions with isolated stubs:
local transfer advances zero DSP periods, actual kernel pointer updates queue
periods. This is source evidence, not a physical audio simulation.

Production daemon, Home and RetroArch preflight retire the shared transport.
Restore the ordinary direct hw/plug/speaker-EQ route, unchanged UCM/mixer,
headphones and game audio. The old private marker is retired. Stale shared
configuration must not be accepted for a new guest. Any future independent
shared transport requires verified physical progress on both ALSA hw_ptr and
appl_ptr, not merely RUNNING; the dormant fixture enforces this. Direct Home
cue/tail and close remain on the worker while launch animation/preflight run;
guest handoff still requires the actual release ACK. This removes the late
retained shared anchor teardown, not necessarily the direct hardware close
delay. Speaker audibility and new launch timing require a handset retest.


## Physical evidence and design
Actual Lite menu traces show open 1?4 ms, setup 720?918 ms, drop and
explicit hw_free 0 ms, close 1381?1596 ms, launch handoff 1613?1849 ms.
This is not the nominal ring-buffer latency. The pinned RG DS route is
also direct ALSA; ROCKNIX SM6115 uses shared PipeWire ownership, whereas
our raw Qualcomm route closes/reopens the physical playback device
between the menu and each guest.

The actual pinned Q6ASM playback advertises MMAP, MMAP_VALID,
INTERLEAVED, BATCH, SYNC_APPLPTR and S16_LE. Period and buffer are
constrained to 480-frame steps; the private candidate retains 48 kHz
stereo S16_LE, period 960 and buffer 2880, not a blindly reduced buffer.
Pinned ALSA 1.2.15.3 pcm_direct initializes the slave, sets boundary
stop/silence parameters and starts it; dmix client hw_free is a no-op
and drop only stops that client's timer. The UI holds a separate named
dmix client without writing samples. This is *one* shared hardware
slave, not a second raw PCM owner. Each existing menu/guest client
still closes independently. Speaker EQ remains before that same dmix
slave; capture, gain, UCM, amplifier, rate and board power settings
are unchanged.

## Fail-closed private owner scope
The immutable marker /etc/banana/duolite-owner-shared-audio-test must
be a root-owned 0644 regular file containing exactly
duolite-shared-audio-owner-test-v1 followed by a newline. It is effective
only with immutable Lite board and owner-local SD test markers, read-only
root and no update-enabled. Do not ship or activate it in a public or
OTA-qualified root. The ordinary direct config remains unchanged. RetroArch's private preflight
checks actual base/profile and only the exact RA v1.22.2 core, content-folder and game override filenames from verified library_name values. No recursive config walk; unknown core/archive/playlist or unreviewable selected path uses direct. Nonblocking open refuses FIFO/raced non-regular files.
Custom/uninspectable device or driver requests use the direct-exclusive
handoff without editing saved preferences. When the exact live shared
route and retained process are verified, only the board-owned disposable
last append carries audio_driver = "alsa" and audio_device = "default";
the test logs it explicitly.

A reservation is created atomically before opening the named raw dmix
client. The actual client type and negotiated 2880/960 are checked; the
underlying actual /proc/asound playback status must be RUNNING, with
MMAP_INTERLEAVED, S16_LE, 2 channels, 48000, period 960 and buffer 2880,
while the non-writing client is PREPARED. The exact default/optional
EQ route must target this shared node. A failed validation closes and
clears the reservation, marks this boot's private shared route refused,
and bananad restores direct without a hardware UCM change. No guest
launch is acknowledged while its requested audio route is pending.
Stale dead/reused process reservations are cleared only with process
identity evidence; malformed live reservations fail closed.

The ordinary menu-client cue/tail and close receipt are preserved.
Only explicit compatible guest launch may keep the validated anchor;
the hardened namespace/other SA path requests exclusive direct and
waits for the anchor/client closure and direct publication. After the
guest is reaped, prime clears exclusivity. The 60-second menu idle,
disabled sounds, actual route change, shutdown and suspend release
the added owner. A route or suspend quiesce blocks new opens and waits
for the complete retained owner close before proceeding; if suspend
cannot quiesce, it cancels rather than retaining an extra owner.
If a shared guest is still running, it may retain the prior dmix client.
There is no guest-close acknowledgement in the existing RA/BF audio
reinit protocol; the established UCM/speaker mute sequence then publishes
direct, and guest AUDIO_REINIT closes its own old PCM before opening the
new one. The prior physical PCM status is logged observationally, not
declared closed. Shared ownership stays deferred for this exact live
game PID and the UI cannot create another anchor until the game reaps.
The next menu/guest can re-enable sharing.

## Validation
The actual pinned target ALSA config parser (QEMU, no PCM opened),
real Sound worker with mock ALSA/open-close counters and exact route
fixtures, and real bananad UCM/route fixtures cover shared launch/return,
direct-only SA, pending close, bad underlying state, fallback, malformed
config and stale process reservation. These are source/ABI/fixture
proofs, not physical audio or speaker delay measurements.

On the owner SD only, measure a normal speaker RA/BF launch and quit,
then headphone launch/quit; compare the shared-anchor validation,
handoff route/retained flag and actual guest audio phase logs. Check
audible cue order, stereo, volume, sound/first frame timing and
repeated launch. Check the isolated SA direct route, jack/BT transition,
60-second menu idle and suspend/resume. A failed actual MMAP/ALSA
contract automatically returns to ordinary direct for this boot.
The prior ~1.5-second physical close should be avoided only while
the same validated dmix slave is retained; actual physical behavior
remains to be measured.
