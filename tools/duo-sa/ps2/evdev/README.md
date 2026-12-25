# Lite PS2 evdev replay

Use an isolated, disposable copy of PS31 menu-ui, with the existing
owner-dashboard-check headless script and a trusted extracted root. Run
python3 inject.py from its parent **once**, then rebuild the test UI.
This changes input.h and main.cpp for testing only. Never install the test UI.

In each mode start with fresh output and data directories, in ko and en.
Use the same 1280x960 dashboard check and assets as the original readback
UI. Pass the following variables to the test UI only.

* TEST_BUTTON=1 selects BTN_DPAD_DOWN (Lite button layout).
* TEST_STICK=1 selects ABS_Y (synthetic left stick navigation).
* Both unset selects ABS_HAT0Y (external controller layout).

BTN_MODE, BTN_EAST and BTN_SOUTH drive F, confirm and back. The pipe sends
both edges through Input::read, including presses before pause confirmation.
The harness sends a pause request through Armsx2OwnerMenu. It replays
missing, wrong-token and wrong-operation replies before a matching reply.
Only editorOpen() can unlock input. The replies are synthetic. This does
not exercise live transport, device enumeration, simultaneous guest input,
kernel grabs or physical latency.

With directories readback-ko, readback-en, button-ko and button-en, run
python3 compare.py readback button. Repeat with hat and stick. The original
UI supplies the reference snapshots. Check five settings independently of
the reference image under the expected game key.
