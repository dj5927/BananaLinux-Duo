# Duo Lite held volume and clean menu cues

The RG DS and Plus DTS enable Linux autorepeat in gpio-keys-volume.
The old Duo fork and the current RG DS-derived daemon listen for those
repeat events, but Duo Lite uses a GPIO input for Volume Up and a
separate PM6125 RESIN input for Volume Down. Neither emits a useful
repeat stream on the pinned device. A board-only monotonic timer now
repeats native presses after 330 ms and then every 100 ms when the
normal mixer accepts steps at that pace. The same existing mixer,
volume step, limit, OSD and persistence paths are used. Event capability
and source name/bus distinguish the GPIO and RESIN inputs from external
pads, the power button, and virtual inputs. No kernel repeat state is
overridden. Other boards keep their original behavior.

Every timed step rechecks the same evdev descriptor's held-key state.
There is no replay/catch-up burst after delay. Release, stale/rescanned
or disconnected devices, incomplete evdev reports, a lid close, sleep
or shutdown stop the hold. An Fn change cancels the gesture rather than
changing its target mid-hold. Fn already held when the volume key is
pressed still selects the existing brightness action. Mixer errors
are not hidden or converted to brightness. Nothing touches the PA,
UCM, speaker EQ, or audio routing in this work.

On Duo Lite only, the game-launch ready cue can be requested by both
the menu engine and its generic button/touch handler. Those duplicate
requests are collapsed. A normal Ready asset owns the launch; a
theme with Ready disabled may fall back to its Insert cue. Repeated A
within the launch animation does not add Select. Menu sounds have one
voice: one recent queued cue can follow a playing cue without cutting
it off or summing into it, and stale navigation is dropped rather
than replayed after a long chime. The release path keeps its bounded
silent tail even if the last clip was already submitted just before
handoff. Ordinary engine Select/Fav cues stop requesting a PCM close,
so navigation does not reopen an otherwise warm playback stream.
The original RG DS audio worker is unchanged.

An actual cold DSP open (including long idle) may still take time.
Neither the PCM buffer tuning nor hardware gain was changed.
The first-cue log is ALSA acceptance, not measured speaker latency.

Tests: the daemon volume fixture drives production input and volume
callbacks using wrapped evdev/mixer calls, without touching devices.
The extended menu sound fixture exercises the production Sound API
with delayed mock PCM, checks one complete launch cue, its tail, no
mixing, warm navigation, and alternative notification behavior.
Both fixtures ran on host and AArch64 QEMU. Existing ALSA reload and
Duo mixer/board tests also pass. Actual hardware hold cadence, top OSD
behavior, and audible cue timing still need a physical Lite comparison.
