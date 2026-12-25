# Duo Lite bounded PCM recovery (private physical-test candidate)

The actual Lite BananaFront PicoDrive log showed PCM setup 879 ms, but it
does not identify a kernel stop/config cause. The pinned ALSA 1.2.15.3
`snd_pcm_recover` implementation already calls `snd_pcm_prepare` for
EPIPE, and for ESTRPIPE polls once per second without a fixed bound.
BananaFront's render-thread recovery formerly called recover, then
prepare again and prefilled half a buffer of silence. In addition it
could retain another full buffer of audio not yet accepted by ALSA.

The Lite portrait path now resumes at most once per frame, defers
EAGAIN/EINTR without a sleep, prepares once when actual recovery requires
it, and does not inject silence before normal game samples. The existing
start threshold, rate, period, mixer, gain and hardware routing stay
unchanged. Only when PCM has not accepted samples, the pending software
queue retains the newest half-buffer, bounding stale audio at the
existing target fill. Pause-menu cues continue to use their same PCM.
The asynchronous opener is joined before close or reinit can acknowledge
ownership; a failed setup is not published. Close now reports drop,
hw_free and plugin close separately. Non-Lite policy is unchanged.

The test compiles exact patched audio.c with a mock PCM and real pthread
and never opens a sound device. Physical speaker/headphone, route-change,
underrun and startup/quit timing need real Lite testing. These software
changes do not prove the reported ~879 ms hardware setup or historic
~1.5 second hw_free/close delay is fixed. ROCKNIX's pinned SM6115
configuration uses a shared PipeWire/ALSA ownership stack; Armada's
official supported SM7750 architecture also uses shared PipeWire. Do
not blindly reduce hardware buffer size or alter speaker power/EQ;
a broker requires independent physical route, stereo, jack and power
qualification first.

The Lite-only reopen path refreshes ALSA's global config after joining
the previous opener and confirming the old PCM is absent. If refresh
fails, it refuses the new open instead of accessing stale shared/direct
routing. Stock other models do not change. Actual audio mock covers both
successful refresh and failing refresh with no attempted PCM open.

Private Lite timing labels BANANA_DUOLITE_BF_FIRST_GAME_PRESENT and
BANANA_DUOLITE_BF_RESUME_GAME_PRESENT carry the absolute CLOCK_MONOTONIC
milliseconds observed by the existing completed DRM event path. A new
actual core frame must submit and change pending to complete; partial
dual-panel completion, rejected submits, duplicates, old menu frames,
changed DRM route and stale/no pending events are not counted. No wait,
new rendering, or synthetic display latency result is added.
