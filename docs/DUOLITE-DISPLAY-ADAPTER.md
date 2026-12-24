# Duo Lite display adapter

The UI base is RG DS v0.8.0.41 (`c7fbeb2a728c99e79fb744cd1265351296e4b0c4`).
The device-facing reference is the materialized Duo Lite alpha.5
(`75082d42dae3904f8335be9c1d5361359cce4e85`). No old menu, launch
policy, game settings, art, sound or Type-C storage policy is substituted.

| Panel | Connector | KMS mode | Clockwise scanout | Logical output | Shared-height UI canvas |
|---|---|---|---|---|---|
| Upper | DSI-1 | 1080×1920 | 270° | 1920×1080 | 1707×960 |
| Lower | DP-1 | 1280×960 | 0° | 1280×960 | 1280×960 |

Scanout uses the pitch returned by each dumb buffer, not the other
screen's stride. The 960px common layout scale preserves the original
controls; the upper display is fitted to its own electrical mode.
Known upper touch uses the inverse transform; the lower is unrotated.
If both built-in touch paths are configured, an unmatched touch device
does not take either role. The hardware environment is read from the
board overlay both at init and by the separate UI respawn process.

The renderer does not submit to a panel owned by a guest. A caller may
request the upper panel's F-menu shadow buffers **only after** stopping
a guest with the verified Duo top-only lease. It must check
`originalMenuActive()` before rendering; a failed handoff leaves the
guest in control. Merely possessing a top lease does not imply a safe
borrow. The paired common .41 Home scheduling remains the launcher
default; standalone independent flip tests exercise the device-side
boundary without forcing a new launch policy.

Run `ui/tests/duolite-display-adapter.sh` with libdrm development files
and a host C++17 compiler. It uses mock DRM callbacks and memory, not a
real graphics device. Native Qualcomm modesetting, refresh, brightness,
touch panel behavior and suspend/handoff still require hardware testing.
