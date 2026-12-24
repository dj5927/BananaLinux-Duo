# Duo Lite RetroArch: printed face buttons

The first private Lite launch writes the RG DS udev numeric face IDs
into RetroArch's SDL2 session. On the native Lite SDL GameController,
the built-in GUID applies raw positions A=b1, B=b0, X=b2, Y=b3; RetroArch
then receives SDL canonical A=0, B=1, X=2, Y=3. The previous Nintendo
launch therefore inverted A/B, and Xbox did not invert A/B. Saved
RetroArch game/core remaps could additionally redirect the face keys.
N64's separate one-stick autoconfig directory also lacked the bundled
Lite SDL2 profile.

The forced layout path is now a board-only RetroArch build/launcher
policy. Nintendo uses the four printed keys; Xbox swaps both pairs.
Individual retains settings and remaps (including individual A/B and
X/Y switches with SDL IDs). No forced A/B/X/Y player binds are appended
to the Lite launch or saved to a card. The native game read checks the
known GameController mapping and exact name/VID/PID on the first port.
A raw SDL joystick, a foreign pad, a different SDL mapping or the
RetroArch menu is excluded. The game-only patch covers both individual
button queries and the libretro bitmask. It keeps unrelated remap
sources, including a non-face remap to a face destination, and doesn't
rewrite the user's game/core remap files. The suppressed native
face-from-remap contribution cannot also trigger a saved face-to-stick
or face-to-shoulder destination. Other drivers/frontends/boards are not
selected by this hook.

The one-stick autoconfig gets the same SDL2 native profile with only
the four right-stick-axis directions removed. D-pad, shoulders, left
stick and trigger axes stay in it. RetroArch's standalone menu retains
its own frontend layout, not the gameplay override.

Validation: run tools/tests/test-duolite-retroarch-faces.py with a
writable TMPDIR. It replays the production launcher and post-build
profile copy under fake parents and checks forced/Individual, RG DS,
normal/N64 and standalone App. The C fixture
tools/tests/duolite-retroarch-faces.c consumes the actual patched
RetroArch helper and libretro header; optionally define
BANANA_TEST_REAL_SDL2 and link SDL2 to exercise a real virtual
GameController. Build the same C fixture statically for AArch64 and
run with QEMU. These are source/input ABI checks, not gameplay or a
physical native pad attestation.
