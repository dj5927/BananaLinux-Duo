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
Use a unique ordinary private XDG_RUNTIME_DIR `/run/banana/qt-<generation>`
mode 0700 and private named Wayland socket `wayland-banana-qt` for the
Qt client only. The root-owned reviewed supervisor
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

The concrete source candidates in this directory use these fixed interfaces:

- `bridge-wire.h`: little-endian BQF1 frame/status packet, 56 bytes:
  magic[4], version=1, kind, reserved=0 (u16), generation[16], seq(u64),
  width/height/stride/fourcc(u32 each), payload bytes(u64).
  Kind 3 SESSION_READY has seq=0, exact geometry/fourcc, payload=0; not a
  displayed frame. Kind 1 FRAME has the corresponding capture seq and
  actual parent-buffer byte count. Kind 2 STOPPED has the exact stop seq and
  zero dimensions/fourcc/bytes. Parent waits for READY before first capture.
- BQC1 control packet, 40 bytes: same 32-byte prefix, then two u32 args.
  Per-channel sequences start at 1 and increase once per command; no
  control packet/FD accepted from anyone but exact parent SCM_CREDENTIALS.
  Kind 1 KEY: a=1 up,2 down,3 left,4 right,5 confirm,6 cancel,7 tab,8 backtab;
  b=0 release or1 press. Kind2 POINT a=x,b=y; kind3 BUTTON a=1 left,b=0/1.
  Kind4 STOP and kind5 CAPTURE use a=b=0. Input module never accepts CAPTURE,
  capture peer never accepts input. No system hotkeys.
- Both direct child processes require `BANANA_QT_PARENT_PID` equal to
  actual getppid(), `BANANA_QT_GENERATION` exactly 32 nonzero lowercase hex,
  `BANANA_QT_WIDTH` and `BANANA_QT_HEIGHT` exact parent geometry.
  `banana-weston-parent-module.c` receives only `BANANA_QT_AUTHORITY_FD`
  (server end private Unix stream) and `BANANA_QT_INPUT_FD` (seqpacket).
  `banana-weston-capture-peer.c` receives only `BANANA_QT_CAPTURE_FD`
  (client end), `BANANA_QT_FRAME_CONTROL_FD` (seqpacket), and
  `BANANA_QT_FRAME_FD` (parent memfd). Child closes/marks CLOEXEC its
  inherited descriptors. No device FD or arbitrary socket fallback.
- Parent starts the fixed headless Weston with only the exact authority
  module and kiosk shell, then fixed capture peer and fixed diagnostic.
  Parent keeps separate input/frame sequence counters. Captures are
  bounded, one outstanding; peer disconnect/timeout/failure terminates
  this private session. On normal stop send input-module STOP first and
  frame-peer STOP immediately; module revokes authority/releases virtual
  keys, waits at most 2s for exact capture client disconnect, peer cancels
  and disconnects before STOPPED. Parent then waits for **both** exact
  child exits and Qt app exit before returning the menu or closing buffer.
  A partial/disordered stop never qualifies physical success.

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
stop sequencing. `test-bridge-wire.c` checks the actual C wire and native
SCM_CREDENTIALS, leaked/zero-length/truncated ancillary FD refusal.
The concrete module and peer have passed host syntax-only compilation
against the actual pinned Weston source and scanner-generated client
protocol. They have **not** yet been linked or executed against a built
Weston target. The Python authority model and host wire fixture are
independent non-device evidence, not a Qt display qualification.

## Required actual test, separate from library presence

1. Actual corrected Qt target build / ELF and ABI inventory, exact
   Weston target-only build and notice/ABI/recursive dependencies;
   no host tools, unrelated daemons/backend modules or unreviewed
   binaries.
2. Implement and compile only the pinned authority/virtual-seat module,
   trusted bridge client and exact parent display supervision; static
   and actual QEMU/host non-device transport fixtures must pass.
3. Compile the fixed `banana-qt-widget-diagnostic.cpp` ARM64 client using
   the exact matched Qt 6.12.1 target SDK. It requires the exact named
   private runtime path, Wayland QPA, full-window geometry/DPR1, and
   app-local QT_DEBUG_PLUGINS=1 and WAYLAND_DEBUG=1. Logs must show the
   real Wayland QPA, actual xdg-shell configure and committed surface,
   while capture readback verifies pixels from the compositor rather
   than QWidget's own render buffer: sample the three band colors
   RGB(24,56,96), RGB(216,40,60), RGB(35,170,90) away from text/cursor;
   the central block starts RGB(42,42,42) and changes RGB(245,220,65)
   upon the selected virtual input. Wrong socket, ordinary Qt client
   capture, bad geometry/format, malformed peer and timeout must fail.
4. On an expendable owner-authorized external SD, physically verify
   the first visible fullscreen diagnostic, correct top rotation and
   colors, lower menu retains its role, selected input and quit,
   no stale frame or input capture, return to menu, lid/suspend
   behavior and no competing DRM master. Until then no model-specific
   live display claim. Pixman software diagnostic is not GPU-capable
   PS2, Dreamcast or modern Qt emulator WSI qualification.

### Exact nondevice projected-root probe

`probe-qemu-widget.py` is a separate source-only controller, not a compile or
composition permit. Only after actual matching target providers, fixed bridge
artifacts, ABI/closure and the private projected SquashFS are independently
reviewed, supply the exact candidate and its projection receipt with an
independent JSON review:

- scope: `reviewed private fixed Qt projected root nondevice fixture only`
- model: `lite` or `sm7750`; geometry width/height 1707/960 or 1920/1080.
- candidate: exact bytes/sha256 of the ordinary reviewed SquashFS.
- projection_receipt_sha256: exact actual projected root receipt SHA.
- artifacts: exact relative paths and bytes/sha256 for the six fixed
  Weston/backend/kiosk/module/peer/Widget artifacts and actual Wayland QPA
  plugin(s) (the fixed allowlist in the controller).
- physical_qualified and distribution_approved both false.

Run as the unprivileged native build owner, isolated two-CPU affinity,
minimum 5 GiB RAM/40 GiB disk, a **new** ordinary output directory, and the
actual parent network namespace identity. The controller extracts its own
scratch root from the exact candidate, refuses special nodes, stages only
its fixed local x86_64 QEMU executable/loader/five initial dependent libraries
plus exact pinned native libgcc_s.so.1 (lazy host pthread_exit unwind) in
the scratch (never in the candidate/distributable root), then starts the
inner probe in a distinct user/network/mount namespace with only the build
owner mapped to the fixture root. It mounts no real device or host path.
Three fixed children use per-child chroot, direct parent PID and descriptor
allowlist; interruption kills only those children.

The positive receipt requires actual guest AArch64 Weston/peer/Widget
processes, exact authenticated SESSION_READY and frame packets in the
parent's resize-sealed memfd, actual three RGB bands and center change on
confirm, another real capture on virtual pointer click, Escape/clean app
exit, module then peer STOP, matching STOPPED, all three exit 0, actual
Wayland Qt plugin load trace and no guest DRM/evdev/seat path open attempts.
The exact reviewed candidate remains unchanged. All guest stdout/stderr
including QEMU syscall/Qt/Wayland debug logs remain in the separate probe
output; the receipt is **not** a physical KMS/lower-screen/menu-return,
physical input/rotation, performance, or public release claim.

`test-probe-qemu-widget.py` verifies real native ancillary credentials and
foreign FD rejection, fixed control bytes, XRGB sampling, trace rejection
and special-node refusal. These host fixtures do not run target children.

The actual Lite Weston 14.0.2 named build uses the upstream private
`usr/lib/weston/libexec_weston.so.0` alias to
`libexec_weston.so.0.0.0`. Its fixed stock executable uses RPATH
`/usr/lib/weston`, and the stock kiosk shell RPATH `$ORIGIN`. The
read-only Weston collector recognizes only these exact two stock runtime
RPATH entries and this exact private alias/provider, without a new generic
libdir alias or arbitrary RPATH search. Other newly selected providers
with any RPATH/RUNPATH remain unadmitted. If a raw named dependency has a
build-host RPATH but the existing reviewed reference provider fulfills its
complete reverse symbol-version ABI and has no RPATH, preserve the reference
bytes and record the raw identity/RPATH without projecting it. Repeat against
the actual final pre-Weston root. Do not strip/remove RPATH or replace
providers without separate exact byte/ABI review. Qt final projection and
custom bridge artifacts keep their independent strict no-RPATH policy.

