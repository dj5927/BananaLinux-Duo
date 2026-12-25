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
