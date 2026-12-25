# Lite ARMSX2 in-game panel integration

These are incremental source patches for the independent Lite development
tree. They are not a flashable update. They do not apply to the original
RG DS UI or to an arbitrary main checkout.

* Apply bananafront-pad.patch at the P8 BananaFront UI root with patch -p1.
  Supply the existing MIT armsx2-owner-menu.h from the 2026-12-25 ARMSX2
  settings candidate next to main.cpp and copy ../lite-options.h to src.
  Recompile the UI including the game panel. Use one active panel at a time.
* Apply engine-bridge.patch with patch -p1 to the same date's combined
  profile and token protocol candidate (Main.cpp and
  run-owner-armsx2-menu-token). Rebuild the Lite ARM64 engine. Package
  the resulting launcher as run-owner-armsx2 beside armsx2_owner_profile.py
  and ../lite_profile.py. Update the component manifest from verified output.
  The base engine, device images and private signing inputs are not included.

F toggles the bottom panel. Until the correlated pause reply, B cancels
and normal row activation is blocked. D-pad up/down changes the cursor,
left/right changes the slot, A activates, B returns. A state operation or
speed change already submitted takes priority over queued resume. When
resume fails, another panel request retries resume. Do not advertise a
native MENU_TOGGLE or a Qt settings window for this headless engine.

Validation used zero-fuzz application and byte comparisons against the
compiled source, synthetic ARM64 pad input, KO/EN image readback, and
launcher fixtures. Real input release, controller isolation, mode changes,
save integrity, and frame pacing still require hardware verification.
