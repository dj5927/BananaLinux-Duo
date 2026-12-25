# GBA DS separate owner-test lane (not production admission)

Base exact 7343c6f9dc88de9c15a904127b3c3ba245c36f00. Existing GBADS
2b7130a3, exact static mGBA 143adf5a, target SDL2 2.32.10.
Default package still compiles with GBADS_BANANA_DUOLITE_COMPILE_ONLY,
no active route or deploy changes. The special private test scratch build
adds GBADS_BANANA_DUOLITE_OWNER_TEST=1 to the exact package compile flags.
No network/account/update, stock launch, new DRM master, or original save
import. All test battery files and states are independent:
 /data/banana/owner-sa-test/gbads/{saves,states}.
Direct only uncompressed unique-basename GBA ROMs from the real GBA shelf.
Native own state CRC and transaction remain; no public/shared save proof.

On a separate, explicitly reviewed owner-only SD derivative (not OTA),
install the freshly compiled test binary at /usr/lib/banana/gbads/lite/gba-ds
0755, the two files in board/duolite/owner-test at the corresponding
/usr/libexec/banana paths (0755 launcher, 0644 helper), and exact immutable
root-owned /etc/banana/duolite-gbads-owner-test containing
"duolite-gbads-owner-test-v1" followed by exactly LF. Retain exact existing
owner-local-test-only marker, no update-enabled, no qualified marker.
Never place marker in production/buildroot overlay. Original inert candidate
and its licenses remain unchanged. UI per-game emulator GBA DS (TEST)
only; no default/Store route. Reuses the real parent top-only lease and
acknowledged lower memfd transport, same PID, lower touch and native stock
menu. It relies on actual parent audio handoff; performance and physical
lifecycle still must be tested. This lane is Lite only; no SM7750 inference.

Verification: exact prior-patched source applies 0005 with zero fuzz;
actual native AArch64 targeted package rebuild and link, no new ELF NEEDED
or RPATH; synthetic fixture checks isolation, duplicate ROM, bad raw
size, symlink, alias, recovery and unchanged original saves. Physical
ROM/game, actual panel flip/PCM, save flush and return test outstanding.

## Required strict top flip revision
Never compose the initial test binary without strict revision. Shared SDL2
patch 0008 changes only explicit private owner-test generations:
BANANA_GBADS_OWNER_TEST=1, BANANA_DUCK_OWNER_TEST=1, or
BANANA_SATURN_OWNER_TEST=1. It does not admit leases; the actual original
Lite single top owner validation remains. A top frame now advances the
back/front index only after a successful DRM ioctl and exact bounded
token+CRTC acknowledgement. On missing/replayed/foreign acknowledgement,
timeout or failed/ambiguous submission it latches failure and never writes
another scanout buffer. GL offscreen checks readback errors and propagates
the strict display failure to SDL. Native GBADS 0006 confirms software
renderer and catches actual presentation errors, exits nonzero after the
existing orderly save shutdown. Use exact existing immutable Retroid
Nintendo SDL2 controller mapping, never an RG DS mapping.
The actual native library is ABI-compatible (same SONAME/NEEDED and 839
exported symbol name/type/bind set, no RPATH). Strict native GBADS has
same interpreter/NEEDED as inert candidate. Synthetic host C tests verify
the real flip state/parser on ordered ack, wrong/truncated/replayed event,
timeout, rejected submission, pending reuse and token exhaustion.
Physical panel events and performance remain unverified.
