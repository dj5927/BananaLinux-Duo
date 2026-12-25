# Lab54 NES core audio round trip

Follow HANDOFF.md for the isolated ARM64 test environment, menu-handoff
and the Layout51 client configuration. The synthetic shared library from
that test is not needed for these commands.

    python3 -B test-nes.py
    python3 -B graph.py ROOT ROOT/usr/lib/banana/sm-audio-test aligned --nes banananes --cold CLIENT_CONF
    python3 -B graph.py ROOT ROOT/usr/lib/banana/sm-audio-test aligned --nes fceumm --cold CLIENT_CONF

The diagnostic builds a small original mapper-0 program in the temporary
test directory. It waits for vblank, plays two NES pulse frequencies in
order and stops the channel. There is no third-party game data. The harness
loads each selected core directly from the mounted image. BananaNES is the
default NES route. Running FCEUmm here does not change the assigned core.

For each output format the harness first records RetroArch directly to a
float PCM file. It then runs the same content between release and reacquisition
of a single menu sound object using a shared PipeWire graph. It compares all
stereo samples in the reference interval with a tolerance of four signed
16-bit units and independently checks channel agreement and pulse periods
in eight windows. Both menu cues before and after the game must match.

This uses null video and no physical controls. It does not measure sustained
FPS, real amplifier startup, game compatibility, or speed on either handheld.
Normal boot on Lab54 still selects the muted configuration.

## Layout51 comparison

Use the Lite toolchain and Lite menu sound object for menu-handoff. The
Lite root already contains the audio runtime. In place of the shared
test paths run the following against a trusted read-only mount:

    python3 -B graph.py ROOT ROOT ROOT/usr/share/pipewire --nes banananes --cold ROOT/usr/share/banana/front-audio/client.conf --require-clean
    python3 -B graph.py ROOT ROOT ROOT/usr/share/pipewire --nes fceumm --cold ROOT/usr/share/banana/front-audio/client.conf --require-clean

The graph test reports the number of PipeWire graph xrun messages.
With --require-clean a logged xrun or absent log fails even if the PCM
checks pass. Physical playback remains unverified even with an empty log.

The initial Lite BananaNES 16/32 captures matched but both logged an xrun.
An initial FCEUmm 16-bit run logged an xrun and failed at the tail of the
reference. The largest difference was five units where the reference was
-5 and the output was silent. The four-unit tolerance is unchanged.
Two subsequent alternating rounds with FCEUmm passed both formats with
the stock 1024/512 period/headroom and with an experimental 960/960 pair.
Neither setting logged graph xruns in those rounds. This does not isolate
a cause or justify changing the Lite production settings.

A later strict BananaNES run with the experimental pair produced a clean
16-bit waveform but logged one xrun. The new guard rejected that run.
The corresponding strict FCEUmm run also matched the PCM reference and
logged one xrun on 16-bit playback. Both runs stopped before 32-bit playback.

For a diagnostic comparison, --continuous adds node.always-process only
to the temporary file sink. It leaves the installed configuration alone.
With the stock Lite period and headroom both cores produced xrun messages
in the 32-bit run. At 960/960 the first four format runs passed. A repeat
with identical settings logged an xrun at 16 bits for FCEUmm and at 32
bits for BananaNES despite matching samples. Keeping the sink running
did not reliably prevent scheduling warnings. Do not infer a hardware
fix from the successful runs.
