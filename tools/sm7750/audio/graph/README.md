# SM7750 isolated audio build and playback fixture

Lab36 uses the SM7750 Buildroot cross compiler and sysroot. PipeWire 1.2.8,
WirePlumber 0.5.10 and Lua 5.4.8 are rebuilt from the archives listed in
sources.sha256. The Lua archive is linked statically into the policy plugin.
The private image carries the restricted runtime under
/usr/lib/banana/sm-audio-test with local license notices. No global ALSA
configuration or boot-time service is installed. Do not redistribute the
private image or interpret this test as speaker calibration.

Copy this directory to an empty Linux scratch directory without spaces.
Set SM_HOST to the SM7750 Buildroot host directory, DOWNLOADS to the
Buildroot download directory, AUDIO_CONFIG to tools/duo-audio, UI to the
Lab36 UI source tree, and SOUND_OBJECT to its matching ARM64 sound-a1.o.
Use absolute paths. Run the following commands in the scratch copy.

    bash build.sh
    bash test.sh /path/to/extracted/root runtime

For image readback, use the extracted root's usr/lib/banana/sm-audio-test
as the second argument. Keep QEMU and the temporary directory on a
filesystem that supports Unix sockets. Use trusted builds only. Test logs
and synthetic recordings stay under the printed temporary directories.

The server uses an ALSA file sink with a null slave. The client and the
menu use the same private socket. The test supplies a route in QEMU's
temporary guest prefix and explicitly selects the Duo warm worker. The
actual read-only lab session still suppresses cues on the muted profile.
No mixer writes, DSP startup, real jack detection or runtime audio approval
are part of this test.

The stereo probe sends 20, 240 and 10 ms signals. Primed mode adds 20 ms
of silence before the marker, an 80 ms tail, a 60 ms client buffer and at
most one logged underrun recovery per client. It checks all 12,960 signal
frames and both channels. These probe settings do not change emulator
timing. The second test uses the real menu sound object with scroll and
select WAVs and checks the waveform after 48 kHz conversion. The script
fails on missing or changed samples. Keep all failed runs when reporting
results. A file sink under QEMU cannot establish speaker latency or
guarantee uninterrupted playback on a handheld.

Lab36 readback with the 480-frame probe writes and one allowed prepare
completed two of three paired trials. In the other trial the 32-bit path
reported an underrun at client frame 2880. The subsequent waveform check
detected a mismatch at frame 72 of the second signal. Earlier cold and
tail-only trials also saw truncation and write failures. The guard is
deliberately strict. Do not enable hardware based on these results.

## Muted startup and software gain

In the same scratch directory with the compiled probe, run

    python3 -B test-level.py
    python3 -B graph.py ROOT STAGE aligned --prime --gain

This mode sets mute and both channel volumes at node creation. It checks
the sole private sink before playing a muted cue, 50%, mute, 75%, mute.
It reads back each change before unmuting. A failed transition requests
mute and invalidates the session. Discard the graph even if that last
request fails. The exact wpctl response format is specific to this build.

Two repeat trials on mounted Lab41 A under QEMU captured all 9,600
expected active stereo frames per format per trial. The test checks the
cubic volume curve, both edges, channel polarity and silence within five
S16 units. PipeWire logs still contained 0 and 3 xrun lines for S16 and
S32 in the first trial, 1 and 1 in the second. This measures synthetic
samples only. The subprocess calls are for verification, outside the UI
key path. No speaker, amplifier, hardware route or boot service is enabled.

## First cue on the dedicated playback route

Use a disposable copy of the private Lab52 UI source. Confirm src/sound.cpp
has SHA-256 55ad9c617ba1b02957df33a91a6df4a4458c7c6ba71bd578a3c20916d0589a65.
Apply sm-client.patch from that UI root with patch --fuzz=0 -p1 and
rebuild its sound object with the original SM7750 owner flags. The change
selects the existing front-audio playback file only for the exact client
path used by the dedicated graph. Other configurations keep the previous
route. This does not start the graph or unmute the shared image.

In the test directory use the same ARM64 compiler and the rebuilt object:

    "$CXX" -O2 -std=c++17 -DBANANA_ALSA -I"$UI" menu-cold.cpp "$SOUND_OBJECT" -lasound -lpthread -o menu-cold
    python3 -B graph.py ROOT ROOT/usr/lib/banana/sm-audio-test aligned --cold CLIENT_CONF

Replace CLIENT_CONF with the extracted Layout51
usr/share/banana/front-audio/client.conf. Run in an isolated Linux VM with
no host /run/banana/asound.conf. The server and session manager are ready
before testing. No preceding probes or intentional wait between prime and
play. The first cue is scroll and the second is select after release and
reacquisition. Each gets 700 ms to finish before release. This tests
client startup and complete stereo waveforms, not cold boot or speaker
latency. The regular --menu mode retains its warmup and legacy route.

The shared front-audio client now requests a 40 ms buffer, two periods of
the aligned 48 kHz graph. The legacy and test-route paths retain 30 ms.
In a Lab53 file-sink readback, the original 30 ms request lost samples in
the 32-bit select cue. Four subsequent alternating rounds at each setting
gave 7/8 exact format runs at 30 ms and 8/8 at 40 ms. The 30 ms failure in
those rounds had the expected active frame count but differed in sample
values. Keep the sample-by-sample comparison. QEMU scheduling can vary.
The 40 ms result is for a separately linked candidate, not the original
Lab53 image. It does not establish a hardware latency bound.
