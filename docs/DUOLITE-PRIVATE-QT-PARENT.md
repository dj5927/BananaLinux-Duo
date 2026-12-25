# Private Qt6 parent display diagnostic (source only)

This is not an emulator route, GPU WSI qualification, generic Qt launcher, or
release. It depends on separately reviewed actual corrected Qt 6.12.1,
headless Weston 14.0.2 Pixman/kiosk, authority module, capture peer and fixed
widget diagnostic. None is supplied by this source commit. The fixed System
Settings action is absent unless the real owner-local immutable root and exact
root-owned runtime paths exist. The additional marker is
/etc/banana/duolite-private-qt-widget-test (root:root 0444, exact
duolite-private-qt-widget-test-v1 followed by LF). No public update marker is accepted.

The parent alone owns the physical KMS master, normal lower Settings page,
and hardware input. A single normal-orientation top canvas is 1707x960 XRGB8888,
6,554,880 bytes, under the 8 MiB cap. Existing Display copy/rotation
maps it once to DSI-1 mounted 1080x1920; DP-1 stays parent-owned
1280x960. Entry checks exact live 60 Hz CRTC/connector geometry, current owned
FBs, drained Home/legacy flips and no lessees. No modeset/lease fallback is used.
Each diagnostic/return submission has a monotonically distinct cookie and exact
top CRTC acknowledgement. No further capture can be issued before the preceding
actual owner flip is acknowledged; the parent never reuses a pending buffer.

ui/src/qt-diagnostic-wire.h is a byte-identical MIT source export of
tools/duolite/qt-headless-bridge/bridge-wire.h from the peer source commit
be007d9b51e44e927f24a64c6c8b774e758f5658, SHA256
18b54975289a09c23a10200542fea3975cbaed7743e9afee807a54797308419c.
It is local to ui/src because Buildroot copies the UI package separately;
do not drift it independently. The parent requires exact Session Ready,
generation, geometry, stride, fourcc, sequence and peer kernel SCM_CREDENTIALS,
one bounded memfd capture; descriptor ingress is forbidden. Only after the
compositor readback of three bands and initial center block does it send
selected top coordinate/button or normalized d-pad/A/X/Y virtual key.
Lower touch and system hotkeys do not reach the guest; B/Start/F exit locally.
A deliberate final Escape closes only the fixed Widget and the parent revokes
module then peer in the same stop turn. Any malformed packet, failed/late flip,
missing child, signal, suspend gap or timeout fails closed.

Fixed executable paths, literal arguments and explicit clean environment
are constructed in the parent. A child receives only explicitly listed
private sockets/memfd plus null stdin/private log stdout/stderr. close_range
CLOEXEC is mandatory before exec; parent-death SIGKILL and each fixed child's
own session/PGID protect supervised cleanup. Exit is observed with WNOWAIT;
the still-unreaped exact leader identity permits cleanup of only its own
session's original process group before waitpid reaps it. No reused PID or
foreign group is signalled. The fixed headless Weston/kiosk, capture peer and
Widget sources expect no spawned helpers; actual target process/open tracing
must verify that, including no descendant escaping its private session. The unique private /run/banana/qt-GEN
runtime directory is removed only after all exact children are reaped; the
0600 /run/banana/qt-GEN.log remains until reboot for owner diagnostic
readback (child file writes capped at 8 MiB). No public service is started.
If a display event cannot be drained or a child cannot be reaped, no success
is claimed: the UI revokes the failed display and uses existing fresh
reopen or restarts rather than reusing pending scanout.

Host fixture ui/tests/qt-parent-diagnostic-test.cpp exercises actual state,
wire, credentials, sealed memfd, bounds, color samples, accepted/wrong/stale
top cookies a real fork+exec inherited-FD allowlist, and an actual in-session helper
exit witnessed by pidfd. It is not a target
link or physical display test. A fresh AArch64 UI build must include new
src/qt-parent-diagnostic.cpp in the actual source/object link (an older
incremental object-only recipe will not contain it). The exact runtime marker,
ELF paths, Qt/Weston/module/peer/Widget source, notice/ABI/closure and packed
root must be independently reviewed before that build is admitted. Physical
owner test must verify first visible bands and correct orientation, center
color input response, safe lower menu, lid/suspend, exit and fresh menu return;
none is inferred from a source/host fixture.
