# Private Qt Wayland usability: parent-owned Pixman diagnostic design

The previously sealed Lite 7343c6 target is a direct KMS BananaUI system:
`/etc/inittab` respawns `banana-ui-session`, which execs `banana-ui`.
No Weston, wlroots, Cage, Xorg or Wayland compositor was selected or installed.
Existing native standalone routes intentionally clear DISPLAY/WAYLAND_DISPLAY.
The independently built Qt 6.12.1 client-only profiles select Wayland client
and protocols but **do not** provide a compositor. Therefore the correct
Wayland QPA plugin by itself is not an actual usable onscreen Qt route.

Do not take DRM master, open a card as root, launch stock Weston DRM, run
`seatd`, enumerate evdev, substitute XCB/EGLFS/LinuxFB, or globally change
startup/environment to make a client appear to launch. The existing BananaUI
parent remains the only owner of the physical KMS scanout and system input.
This design is a distinct owner-local Widgets/diagnostic lane only, with no GPU
emulator or physical qualification claim.

## Exact upstream interface (Weston 14.0.2)

The prior isolated QA witness contains the exact source identity
`weston/weston-14.0.2.tar.xz`, SHA256
`b47216b3530da76d02a3a1acbf1846a9cd41d24caa86448f9c46f78f20b6e0ac`,
2,043,392 bytes. An actual HTTPS-only official archive readback independently
matched this, plus COPYING 1,394 bytes SHA256
`fdb65868f65d0fbdb05c2d3b779e10ce9969fa0c4b9262ba4f260e87086ab860`,
the prior actual notice. This matching source identity is not a new graph
legal or compile permit.

The exact upstream tagged source already has a supported capture path:

- `protocol/weston-output-capture.xml`: privileged framebuffer capture
  (`weston_capture_v1` / `weston_capture_source_v1`), compositor-writable
  wl_shm storage, explicit size/format and completion/retry/failure, one
  outstanding request. This is intended for individual captures, not a
  guaranteed high-frame-rate game stream.
- `libweston/output-capture.c` and `include/libweston/libweston.h`:
  `weston_compositor_add_screenshot_authority` defaults to denial; exact
  `wl_client *` and output identity are supplied to the callback.
- `libweston/pixman-renderer.c`: already fulfills framebuffer capture into
  wl_shm inside its real repaint path. No patch to the renderer/headless
  backend is required for the software diagnostic.
- `frontend/main.c`: module entrypoint `wet_module_init` permits a narrowly
  reviewed frontend module. Do not use --debug: it adds a broad capture
  authority. `libweston/input.c` exports the pinned virtual seat and selected
  input notifications, with declarations in the pinned private headers.
  No private API stability beyond this version is implied.
- `libweston/backend-drm/meson.build` is the only libdisplay-info consumer,
  and exits for a disabled DRM backend. The libseat launcher is built only
  for DRM in `libweston/meson.build`. Top-level Meson unconditionally needs
  libinput/libevdev even for headless; keep their source build dependencies,
  never activate device input and project only actual ELF closure.

Primary tagged source:
https://github.com/wayland-mirror/weston/tree/14.0.2

## Separate metadata and legal lane

Start from the exact independently reviewed corrected Qt runtime profile
for each model, not another board's root. In a new Buildroot source copy at
679b9ead7620bbf193620d1ebf56f53c1764d37a apply the existing Qt backports,
Mesa conditional Wayland, both official Wayland 1.25/protocols 1.49
updates, then `buildroot-weston-parent-pixman.patch`. The new opt-in
selects headless and kiosk, without DRM/RDP/X11/nested Wayland/Xwayland,
GL renderer, seatd/libdisplay-info, screenshare, debug/accessory/demo/test
tools, image JPEG/WebP or test XML. Preserve the old normal profiles'
configuration and recipes.

`observe.py generate` derives a distinct configuration from the actual
resolved corrected Qt config; run a fresh olddefconfig and `observe.py
observe` to collect actual show-info and a named Weston source plan.
It refuses prior package removal and source hashes without exact earlier
actual receipt identity. Compare existing optional dependency changes,
not just added package names. A Weston-only named build must not rebuild
or silently replace Qt6 or HarfBuzz because optional global config flags
changed. Its own library closure must be checked against the existing
exact independently built target and final pre-composition root. Fresh
actual archive verification, actual offline legal-info, notice readback,
strict model-specific named goal admission and independent review remain
mandatory before any target compile. Do not use this metadata as a
compile permit. Do not copy a root's entire named-package output.

`verify-legal-input.py` rehashes this resolved config, graph, exact prior
source/legal receipts and actual local archives. The isolated
`run-legal-only.sh` wrapper permits only `weston-all-legal-info`, with
the separate SM common `sm7750-common-weston-headless-legal-info` alias
guarded by the original GNU Make 4.3 command-variable roster and explicit
source-only opt-in. No compile alias is introduced. Run only after review
in a separate unprivileged network namespace and use `audit-legal.py`
to recheck actual manifest rows/notice hashes against both old correct
runtime and previous isolated actual receipts.

## Read-only transport/ownership design

One dedicated session may be started only by the trusted BananaUI parent
after its immutable model and exact physical display geometry checks.
Use a unique ordinary private XDG_RUNTIME_DIR mode 0700 and private named
Wayland socket for the Qt client only. The root-owned reviewed supervisor
execs only its fixed exact Weston/headless/kiosk/Pixman program and the
fixed Qt diagnostic, with --no-config, no inherited DISPLAY/WAYLAND_SOCKET,
no --debug, no remote listener, no arbitrary module arguments, no DRM card,
no input device or full-seat access. Use close-on-exec and explicit child FD
allowlists, not a generic preload, and verify actual descriptor/open paths
in the launch trace.

Capture authority is exact object identity: the supervisor establishes a
dedicated connected Unix socketpair; the Weston module creates only that
server-side connection with wl_client_create. It records that actual
wl_client identity and its one exact headless weston_output. Its authority
callback grants precisely this pair and denies every other request,
including from the Gtk/Qt app on the named socket or another same-uid
client. Do not authorize by PID/uid alone. Revoke on child/connection
destruction. No desktop-wide screenshot capability.

The trusted capture peer creates only a wl_shm buffer backed by a
parent-created memfd of exact immutable geometry (little-endian
XRGB8888, tightly packed width*4, maximum 8MiB; sealed against resizing).
It requests the framebuffer source and waits for compositor completion
before reporting readiness to the parent over a dedicated AF_UNIX
SOCK_SEQPACKET channel. One outstanding capture; exact fixed packet,
generation nonce, increasing sequence, dimensions, stride, fourcc and
byte count, per-message SCM_CREDENTIALS for the exact supervised child,
no unsolicited descriptors. Parent reads its own buffer, copies to its
existing KMS staging, presents through the existing Display path without
granting physical DRM ownership, and acknowledges only that sequence.
No new capture until acknowledgement; reject retry/size drift, timeout,
peer death, stale generations, duplicate or malformed frames, foreign
ancillary FD, and unexpected output. A real implementation must bound
capture cadence and avoid blocking the menu's pageflips or input loop.
No frame content from another session or device is accepted.

The parent continues owning lower-menu and all hardware input. Forward
only selected normalized, range-checked input to a virtual seat over a
private parent-controlled channel with exact generation and sequencing,
not raw evdev, system hotkeys or power/lid controls. On voluntary quit,
close/revoke the capture client, release virtual keys, stop and wait for
the exact supervised app/module process group, then return the menu
through the existing parent path. A timeout or bad packet fails closed;
no persistent compositor survives. Suspend and power continue to use
the existing parent-owned lifecycle.

`transport-contract.py` / `test-transport-contract.py` implement a
small executable design fixture with real memfd seals, Unix seqpacket,
kernel credentials, actual forked peer, frame acknowledgement and
stop sequencing. The capture object authority is modeled by exact
identity here; this is **not** the live Weston module, device integration,
or an actual Qt/Wayland display qualification.

## Required actual test, separate from library presence

1. Actual corrected Qt target build / ELF and ABI inventory, exact
   Weston target-only build and notice/ABI/recursive dependencies;
   no host tools, unrelated daemons/backend modules or unreviewed
   binaries.
2. Implement and compile only the pinned authority/virtual-seat module,
   trusted bridge client and exact parent display supervision; static
   and actual QEMU/host non-device transport fixtures must pass.
3. Compile an actual ARM64 Qt 6.12.1 Widgets diagnostic with the exact
   matched target SDK using the existing `qt6121-common-sdk/smoke` as
   basis. App-local QT_DEBUG_PLUGINS=1 and WAYLAND_DEBUG=1 must show the
   real Wayland QPA, actual xdg-shell configure and committed surface,
   while capture readback verifies pixels from the compositor rather
   than QWidget's own render buffer. Wrong socket, ordinary Qt client
   capture, bad geometry/format, malformed peer and timeout must fail.
4. On an expendable owner-authorized external SD, physically verify
   the first visible fullscreen diagnostic, correct top rotation and
   colors, lower menu retains its role, selected input and quit,
   no stale frame or input capture, return to menu, lid/suspend
   behavior and no competing DRM master. Until then no model-specific
   live display claim. Pixman software diagnostic is not GPU-capable
   PS2, Dreamcast or modern Qt emulator WSI qualification.

