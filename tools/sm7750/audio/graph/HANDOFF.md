# SM7750 menu to RetroArch audio test

Run in a disposable build VM as in README.md. Use the shared ARM64 compiler
and the object built with the 40 ms front-audio patch. Use the libretro.h
include directory from RetroArch v1.22.2. All tests use synthetic signals or
the two installed menu cues. No ROM, BIOS or real sound card is required.

    "$CC" -O2 -Wall -Werror -shared -fPIC -I"$RETRO_INCLUDE" cue.c -o cue_libretro.so
    "$CXX" -O2 -std=c++17 -DBANANA_ALSA -I"$UI" menu-handoff.cpp "$SOUND_OBJECT" -lasound -lpthread -o menu-handoff
    python3 -B test-handoff.py
    python3 -B graph.py ROOT ROOT/usr/lib/banana/sm-audio-test aligned --handoff --cold CLIENT_CONF

The graph and menu process stay alive across the whole test. The menu
worker plays both cues and confirms PCM release. The test then runs the
image's RetroArch with null video, a temporary home, test.cfg and a synthetic
no-content core. After RetroArch exits the same menu object reopens playback
and repeats the cues. The sink is a file backed by a null PCM. The virtual
ALSA client configuration is supplied from Layout51 as in the cold test.

Expect two complete menu waveforms, 9600 contiguous stereo frames with a
different amplitude and polarity in each channel, then the two complete
menu waveforms again. The test tolerates up to four PCM units of conversion
error and checks each channel. Intentional pauses between cues make the
groups distinguishable. Total elapsed time is not a latency measurement.

The test does not use the actual game launcher, display lease, a physical
amp or a real core workload. The null menu and missing MIDI sequencer can
produce diagnostics independent of PCM playback. Lab54 retains the muted
boot configuration. Do not use this result as live sound qualification.

## Optional timing trace

Add --phase-trace to --handoff or --nes. For each run the test prints
the event list and writes phases.json in the temporary directory.
Each pair contains microseconds since the trace started on the host and
an event label. The parent marks launch, game exit and the return request.
A worker checks the existing logs every 5 ms for core and content loading,
audio setup, format and PCM initialization, graph xruns, cue acceptance,
device close and game unload. The trace records event names only.

Log lines can arrive late, together or out of order across files. An
observed close after launch does not imply that the guest skipped its
release acknowledgement. The test waits for RELEASED before starting
RetroArch. QEMU and host scheduling affect all durations. Launch here
starts at the RetroArch subprocess, excluding the shell launcher and
save setup. Audio acceptance is not acoustic latency. Leave this option
off for the normal waveform checks. Run python3 -B test-phase-trace.py
for the enabled and disabled paths.

## Attribute logged xruns to handoff intervals

Run `python3 -B test-xrun-timing.py` and then
`python3 -B xrun_timing.py LOG ...` on complete handoff logs with
`--phase-trace`. Each nested list represents one trace in file order.
The intervals start at trace creation, launch, game exit, and home return.
Elapsed times are microseconds from the corresponding interval boundary on
the host observer clock. Log buffering and scheduling affect them.

The command fails if it sees an xrun, an incomplete transition or counters
that do not match the observed markers. A target error counted from a state
line without a corresponding trace marker must be investigated separately.
Use the waveform and stream checks as well. This diagnostic cannot establish
either the cause of an xrun or an audible delay on the hardware.
