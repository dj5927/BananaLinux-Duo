# Lite Saturn direct window (SAT39)

Apply direct-window.patch with patch -p1 --fuzz=0 to the original private
Lite Pirry source, **instead of** the SAT13 window patch. Copy lite-surface.h
beside main.cpp. Rebuild the engine and update its digest in the supervisor
and the supervisor digest in the launcher. Keep all existing checks.

Use the OTA34 owner-test SDL2 with 960x540 NEON support (SHA256
971036863dfa151bcd610022b2a4f8ef7a104f8245d5d9f751fc70e97f811efd).
The logical display remains 1920x1080 and the DSI-1 lease remains 1080x1920.
Only the original Saturn resolution, owner test and half-size output
together select a 960x540 EGL window. This skips the intermediate 1080p
output and the separate downsampling blit. Both direct and successful
blit paths read 2,073,600 bytes per frame. This change does not reduce
that payload further. Overlays drawn before scanout can lose detail.

The existing /data/banana/saturn-full-readback marker keeps full output.
2x and 4x retain their large rendering surface and existing SDL behavior.
With a trusted target, run test-surface.cpp compiled for AArch64 under
QEMU and the parent test-profile.py against the staged root.

For the physical comparison use the same scene, clock profile and original
resolution. Capture the window geometry and duo-frame lines in separate
sessions with and without the marker. Compare FPS and flip time. The
legacy SDL blit path omits the read timer, so its read_ms can be stale or
zero. Direct reads and full-size fallback reads update that timer. Never
infer rendering cost from unmeasured time or from the pixel count alone.
