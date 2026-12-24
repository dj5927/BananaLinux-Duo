# Duo Lite presentation and game return

The new RGDS-based alpha.4 had the split CRTC scheduler and damage copy
code but its live launcher only called the RG DS paired presenter. It
also closed and reopened KMS, blanked both screens and rendered a second
black/iris transition when a game ended. This change wires the existing
scheduler and avoids the deliberately black transition on Duo Lite.

- Exact DSI-1 1080×1920 / 270° and DP-1 1280×960 / 0° plus different
  CRTC IDs are required for independent Home and Library. Settings,
  splash, and explicit launch ownership transitions remain paired. A
  game is not launched over unresolved pending menu flips. Transitions
  cannot reuse a pending buffer or submit the previous view's canvas.
- A successful top-only game return keeps the menu's KMS FD only when
  the child was reaped, the kernel confirms its lease is gone, and the
  exact continuously owned lower FB is still attached. Reacquisition
  does not claim or re-show the prior upper FB. Both newly rendered
  menu flip receipts are required before completion.
- When retaining KMS is unavailable (e.g. standalone games that own
  both panels), reopening allocates buffers but does not light them.
  Paint the intended menu into both buffers before the first modesets.
  A live unacknowledged flip is never mixed with a fallback modeset
  on the same FD. A busy master is retried by the event loop instead
  of a blocking 50 ms × 100 reopen loop. Thumbnail jobs are left to the
  normal worker, not all synchronously decoded before the first paint. The RG DS transition is unchanged.
- A game may disable its CRTC or save before exiting. Its shutdown was
  not changed. No guarantee is made about driver/panel blank while the
  guest still owns a panel. Power, backlight, physical transform, touch
  mapping, CPU clocks, refresh rate and panel persistence aren't changed.

## Diagnosing the actual SD test

Menu logs include per-CRTC event windows (duo-flip): paired and independent
Home and Library, top and bottom. A report separates DRM-event cadence,
gaps/vblanks, compose/copy/submit durations, source damage and idle
intervals. The 30-flip window accumulates more slowly on a static lower
screen. It does not measure panel persistence.

For the same core/ROM, test exit with and without opening F; include a
standalone emulator. Read duo-latency phases: quit-command (when available),
guest-exited, each return-vblank, return-fresh-pageflips or first new
return-fresh-modesets, and game-return with confirmation. A modeset
timestamp is ioctl time, not physical brightness time. Compare Home
and Library scrolling on both panels without changing touch or rotation.
If actual events pace normally but eye-visible ghosting persists, measure
the panels separately.

Session-only A/B env variables: BANANA_DUO_HOME_INDEPENDENT=0 keeps
paired Home/Library; BANANA_DUO_HOME_PARTIAL_COPY=0 isolates the top
copy; BANANA_DUO_DISPLAY_TRACE=0 disables the aggregate event windows.
These are not persistent settings or perf changes.

Offline: run sh ui/tests/duolite-display-adapter.sh for actual scanout
copy, mocked DRM queues, both retained/fallback paths and deliberate
failures. Synthetic 17/34 ms scheduling is not measured device performance.
