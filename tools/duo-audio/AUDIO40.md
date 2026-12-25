# Lite direct PCM handoff

Apply the updated front_audio.py to a fresh private SAT39 tree at
usr/libexec/banana/front_audio.py (0755). The old file has digest
7db1915351075cc3eaff4c158ea792821a300630bd0adef8a4443ae4dbd03120.
Use a new inode if the tree shares hard links with the original.

The private SuperDrastic supervisor requests the PCM before entering
the device namespace. Its direct-request lock and the pcm-owner lock
remain mandatory. A byte on a private nonblocking FIFO only wakes the
audio daemon so that it can recheck these locks before its next 200 ms
poll. The regular check remains available if no FIFO can be used.
During startup the daemon can abandon a pw-dump or wpctl probe when a
guest requests ownership. It still waits for its actual audio children
to exit before releasing the PCM. The three-second guest timeout stays.

Run route-test.py, test-handoff.py, test-wake.py and test-inspect.py in
an isolated Linux build environment as root. The last test uses host
Python subprocesses. Repeat the wake and handoff tests with the target
Python interpreter under QEMU. For the waveform test follow AUDIO17.md.
Use a new runtime directory for each run. Record handoff_ms separately
from client setup time, stream time, close time and timing_warning_lines.
Those line counts include related messages from the same incident.

In a controlled idle request just after the daemon entered its wait,
the original host handoff took about 203 ms. With actual ARM64 PipeWire
and WirePlumber under QEMU and a file sink, three SAT39 handoffs took
163–215 ms. Three modified runs took 71–102 ms. All nine modified test
signals matched the expected samples. One run logged a late playback
client. These timings exclude restarting the graph and do not measure
hardware latency, the first menu cue or game FPS.

The same three runs on the mounted Audio40 SquashFS subsequently took
102, 71 and 71 ms, with all nine waveforms intact and no matching warning
lines. Keep the earlier late-client observation in the test record.

## Exit41 waveform localization

Compile the current probe.c and run test-graph.py --markers with the same
file sink. Do not play these test signals through physical speakers.
The left channel keeps the original square wave. The right channel now
encodes deterministic positions throughout all 11,520 frames per stream.
The checker looks for one unambiguous contiguous match and checks both
channels, including the left phase. A unique partial match reports the
missing prefix and suffix and fails. Interior corruption or an ambiguous
match also fails. Run python3 -B test-marker.py for synthetic cuts,
duplicates, channel errors and truncation. Omitting --markers preserves
the original dual-mono test.

One Exit41 dual-mono run contained 11,368 active frames for the second
signal, 152 short. Its repeating waveform cannot prove the missing
position. Three subsequent marker runs and one dual-mono run passed.
This does not rule out intermittent drops. Neither the firmware's ALSA
buffer nor the graph quantum was changed for this test.
