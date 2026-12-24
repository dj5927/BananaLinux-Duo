# Duo Lite: in-game HUD
The key daemon still publishes an atomic /run/banana/osd receipt after a
successful volume change. The visible frame owner consumes it, with no DRM
descriptor transfer, input rebind, or new daemons:

- BananaFront: the validated upper-panel lease can include an optional ARGB
  overlay. The worker paints a logical top strip, rotated at 1:1 into the
  leased portrait plane. This restores the existing state saved/loaded/error
  cards and adds the transparent, outlined fast-forward chevrons (independent
  of the FPS counter). If no usable fourth plane is lent or the first overlay
  commit is rejected, gameplay and its own menu continue without the game HUD.
- RetroArch: exact Lite GL2/KMS output paints volume after its game and menu
  passes; scissor, clear color and color mask are restored. Existing state and
  controller messages are not altered.
- Both native game menus use the same artwork in their existing top canvas.
  The popup is removed by redrawing the underlying menu on expiry.

The Lite qualification image packages no standalone emulators. For a future
standalone port, its active display owner can reuse the C receipt reader and
rectangle renderer in buildroot/duolite-game-hud.h. Do not draw over a foreign
application or assume that an arbitrary PortMaster program supports this HUD.
Production DRM behavior, physical legibility and key-to-popup latency require
testing on a Lite handheld. Run system/tests/duolite-game-hud-test.sh for CPU
fixtures, without any access to a device.
