# Duo Lite audio handoff and pause menu
Alpha6 device log: ALSA setup 726–1051 ms, initial open 1–23 ms;
close 1393–1624 ms after near-zero drop. A 500 ms wait returned pending
before guest launch. A separate log has quit-to-exit 1482/1685/1656 ms;
these are totals, not independently measured guest ALSA close.

The menu's actual close acknowledgment now gates guest start (3500 ms
maximum; an unclosed PCM refuses launch rather than racing another
owner). Ready / Insert fallback schedules one full cue and tail for early
close. The stock 460 ms Ready exceeds the ~360 ms launch animation, so
not all physical teardown can overlap. First warm-up now begins when
the guest is reaped (except Port retry cases), before display return.
The existing 60-second quiet policy remains. A genuine cold PCM or
immediate wake cue can still incur real hardware setup time.

ALSA 1.2.15.3 snd_pcm_close calls drop + hw_free if setup, then plugin
close; hw_free clears setup. Explicitly separating hw_free on Duo
allows the next physical log to locate which operation takes 1.5 seconds;
close always runs, even after an error. BF and RA separately log native
ALSA close timing, BF also opening/setup. Banana EQ's close callback
only frees allocated state; no artificial sleep was found there.
Do not infer a specific LPASS/ASoC timeout or change PM/mixer without
actual driver phase evidence. A shared dmix/PCM broker may avoid full
device teardown only if exact hardware supports it and route/suspend/
latency/audio exclusivity are proven independently; it is not enabled.

BF's actual paused menu used a single nonblocking write of an entire cue,
discarding partial writes, and dropped/reprepared the game PCM at both
menu boundaries. On Lite only, a bounded single voice consumes partial
writes over the existing menu's polling loop; latest recent cue is queued
rather than mixed. Pause keeps the existing native PCM at its half-buffer
target, preserves accepted cue FIFO order; bounded final submission
is allowed for up to 120 ms. No additional hardware owner, no mixer/gain
or suspend policy adjustment. RG DS audio runtime unchanged.
