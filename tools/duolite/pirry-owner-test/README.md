# Lite private Pirry owner diagnostic

This is an opt-in physical test recipe, not default package admission. The
public compile-only guard and source selection remain unchanged. The
repo font provenance retains the original public runtime gate; correcting
the Entypo archive pin from malformed 62 digits to the twice verified
64-digit official archive SHA does not relax that gate.

Prepare the exact selected source and dependencies using the existing pinned
package scripts, then run prepare.py only on a separate prepared tree. The
full ARM64 link was made offline against the exact sealed 7343c6f Buildroot
Cortex-A73 target tools/sysroot. Prepared source main:
014db364b35aaddcc7dd018b9579ab446bcf3a861c9fcc25c9634b45b74c36c3,
header e91aa4f942f641afe316602a44a2b3859b1f23b15412f9bfc7ed75be8616e1e6.
Actual stripped ELF 3962288 bytes,
3964f56ab91517cfb465229da7770037e0bfa44fbabc702cb2836ccdd9ecd310,
GLES/EGL/SDL2, no Vulkan or nonempty RPATH. Exact strict SDL2 separately
reviewed blob: 1d6249c3e1cea0d456b9df0f234b33da58fd53ebc61972f8a1a2d9a580662209.
The 31-provider static AArch64 dependency/version closure and seven host
guards are evidence only; no hardware execution took place.

Install the private launcher and supervisor as the separately reviewed
positive overlay, not in the stock root. Exact readonly board/family/owner
markers, inherited top lease and command FIFO are mandatory, no whole card
fallback. All five SDL swaps use the strict private error/ack gate and
first valid presented frame is the ready signal. Controller-only game
test; outer UI QUIT only. Native GPU-state save/restore and QuickBridge
commands are disabled. Isolated disposable test backup/log under
/data/banana/owner-sa-test/pirry; no canonical save migration. Owner media
only; no game, BIOS or protected media in the payload.

The three exact open-license external font files and original corresponding
notices are separately reviewed private test inputs. No bundled/embedded
font files were compiled. Test actual glyphs, top panel orientation, audio,
controller, clean quit/reacquisition, and disposable 8MiB backup lifecycle
on the owner's real Lite; only then consider a physical qualification
review. No public release or OTA enablement follows from this recipe.
