# Duo Lite full owner-local candidate (not public)

The existing clean 7343c6 sealed witness, model-specific kernel/DTB, original
owner firmware policy, removable SD geometry and one-GiB A/B capacity remain
immutable. No Android/eMMC/EFS, public OTA feed, license/physical qualification,
or user-owned game/BIOS retrieval is authorized by this procedure. Actual
source, ELF, selected source archives, notices, dependency and ownership
receipts remain separate from on-device proof.

## Capability matrix

Names shown to the owner remain the ordinary system/engine names, without
TEST suffixes. A private activation marker/recipe is not a system label.
The following routes require the complete exact privately reviewed payload;
a compile or source fixture is not a physical launch/performance promise.

| Capability | Exact included route in the private candidate | Still needs owner device verification |
| --- | --- | --- |
| Nintendo DS / BananaDS | Native two-panel 1:1 scanout fix; existing guarded owner route | Both screens, frames, touch, return |
| Nintendo DS / SuperDrastic | Per-game explicit native choice with exact owner-local payload | Device isolation, touch/audio, save separation |
| GBA / GBA DS | Per-game explicit GBADS strict native route, isolated saves | Lower owner, frames/input/cleanup |
| EasyRPG | Guarded native launcher, dedicated top and lower control | Content launch/menu/return |
| PC-98 / Kyuhachi X | Compact standalone profile; separate Kairo98 RetroArch route with native settings editor | Actual FPS, options, touch, return |
| PlayStation | PS1 native profile + RetroArch fixes; DuckStation SA explicit standalone choice | Original saves, both cores and separate diagnostic route |
| PlayStation Portable | PPSSPP guarded top GLES/controller route | Actual content, first frame, audio, Quit |
| PlayStation 2 | ARMSX2 bounded render-only Vulkan + rotated SDL presenter; own BIOS required | Diagnostic 640x360/limited FPS, not full native speed or menu |
| Sega Saturn | Pirry/Yaba Sanshiro top-only guarded standalone | Own content/BIOS, graphics, audio and exit |
| Dreamcast | EasyCast/Flycast top-only guarded GLES, no lower VMU or arcade | Own content/BIOS, actual controller/rendering/exit |
| FinalBurn Neo | Actual core and one-pass exact BananaFront private top route; isolated data | Title launch, frame/audio, no ordinary unqualified RA fallback |
| PCE/PCE-CD | Actual verified single MODE1 cooked/raw ISO support and corrected BananaFront/RA routes | Specific user ISO; mixed MODE2/CD audio needs original CUE/CHD |
| Qt6 | Exact Qt 6.12.1 Wayland client runtime, headless Weston Pixman kiosk, fixed module/peer/Widget | A inert; B marker after positive actual QEMU capture. Only fixed Widget, not arbitrary Qt app or GPU emulator WSI |
| Launch/transition/audio | Actual linked BananaUI/RA/BananaFront/bananad shared PCM, retained-frame/ACK and timing trace fixes | Select to first fresh gameplay, menu close, quit to usable launcher, actual audible/picture timing |
| OTA | Actual private signed local updater/CLI; no public check/download | Stage2 only after user backup/expendable SD approval and reviewed identity/key. Never a public OTA or physical rollback claim. |
| Nintendo 3DS | Withheld/deferred | Not included or claimed |

## Source-only assembly and approval sequence

All inputs are exact actual previous approved component fragments. Preserve
the old three-SA derivative and original sealed clean witness. The new UI
must be the independently reviewed actual d85dbaf parent target witness, not
the old 8cd target, and remains hidden without the marker.

1. Approve the separate exact Qt runtime selection JSON. It binds actual
   projected Qt changed leaves only (no same/preserved/toolchain/SDL2,
   OpenSSL or excluded QPA leaves), final Weston repeat against the actual
   Qt reference (only the distinct exact new provider leaves), and three
   actual bridge ELF artifacts. No marker. Use
   tools/duolite/prepare-reviewed-qt-runtime-groups.py with --review,
   --review-sha and a fresh --out. No arbitrary copy. Its three positive
   fragments remain source/actual receipt-bound. The only allowed RPATHs
   are exact stock Weston executable RPATH /usr/lib/weston and its kiosk
   shell RPATH $ORIGIN; other ELF runtime paths must be empty.
2. Export the exact final Git source archive with tar.umask=0022. Use
   tools/duolite/prepare-full-lite-component-plan.py with the known old
   partial plan, Flycast fragment, Qt/Weston/bridge fragments, actual new UI
   and receipt, exact Git archive+commit+hash, fresh --out; each has its
   independent approved SHA. No activation argument for candidate A.
   Source scripts must equal archive bytes; ELF receipts are separate.
3. Run tools/duolite/prepare-expanded-owner-manifests.py with exact original
   witness, sealed manifest, clean root, plan, their approved hashes, and
   fresh private staging. This is manifest preparation only. An independent
   reviewer checks the two exact manifests, group/source receipts and old
   before hashes, excludes public/physical claims, and approves exact SHA.
4. Compose only Stage1-A root using compose-current-owner-sd.py with
   --expanded-root-only and exact independent review. No profile/image/key.
   Actual packed semantic/module/file readback and slot size must pass;
   Qt Widget marker absent. Preserve original libssl/libcrypto and exact
   approved CLI. The actual fixed QEMU target probe requires that exact
   reviewed packed A and its projection receipt, not guessed ELF presence.
   Approve the exact nondevice review and run the actual fixed compositor/
   capture/Widget probe in the isolated scratch harness. It must observe
   matching actual Wayland QPA, three real captured bands, initial/confirm/
   pointer center colors, three clean child exits and no physical device
   opens. Failure leaves A inert, not a final Qt-enabled deliverable.
5. Only after separate approval of actual positive A probe, create the
   exact marker-only selection review and run
   prepare-qt-widget-marker-fragment.py with old inert bridge fragment,
   its SHA, approved review+SHA, fresh output. The marker is root:root0444
   with exact fixed bytes; previous positive groups remain unchanged.
   Combine new bridge fragment and the activation review into the same
   complete plan (same source archive and all other exact receipts/bytes)
   with --activation and --activation-sha. The manifest preparer checks
   actual A receipt/packed identity, exact probe and every fixed ELF/
   captured observation; it refuses any unrelated component/receipt delta.
6. Independently review new B manifests; compose Stage1-B root only. Use
   verify-qt-widget-activation.py with A/B roots/receipts/approved hashes,
   exact positive probe hash, fresh output and explicit safe pseudo limit.
   It reads back actual packed A/B and requires only the exact immutable
   Widget marker new inode, all unrelated bytes/metadata/attrs unchanged,
   and both within unchanged A/B budget. B remains OTA-unprofiled; actual
   QEMU positive proof is nonphysical. Only B after full gates may proceed
   to separately approved private signed local profile/final SD procedure.
7. With explicit owner acknowledgement of a disposable external SD and its
   data-loss/backup scope, independently approve the actual B root/profile
   preparation. Prepare and finalize the private signed local OTA profile
   using the separate reviewed tools in DUOLITE-PRIVATE-LOCAL-OTA.md. The
   finalizer must show exact B plus only three root:root 0444 public profile
   files. The private signing key is kept separately owner-only and is
   never an image/assembly input, output or delivery file.
8. Use assemble-private-ota-owner-sd.py review-template with the original
   witness, sealed manifest, clean boot assets, owner firmware policy/bytes,
   seven-SA review, exact packed B and its receipt, actual A/B marker proof
   and Qt probe, finalized profiled root and exact finalizer/review receipts,
   pinned host-tools manifest, disposable SD acknowledgement and fresh output
   file. Review its exact SHA independently before build. The build command
   accepts the same actual inputs plus --review/--review-sha and a fresh
   ordinary output directory. It rechecks every B and final packed inode,
   only three public profile additions, current kernel/modules and public
   Ed25519 identity. It uses the existing fresh GPT/FAT16/BLS and identical
   profiled A/B roots, unchanged one-GiB slots, zero tails and exact gzip
   readback. The three-partition initial layout still creates the exFAT
   user-data area at first boot; no physical disk or existing data is touched.
9. Run the same controller's verify command against exact reviewed inputs,
   actual image and image receipt+approved SHA, and fresh replay receipt.
   It independently decodes the entire actual gzip, validates GPT mirror,
   FAT16 files, BLS root-A PARTUUID, raw SHA, both exact packed A/B roots and
   zero slot tails. Deliver only the exact independently verified regular
   image, receipt/checksum, owner-only notice, and instructions to the
   owner's local drive. No key, firmware archive, loose root, or public
   upload. Signed private local updates are a separate strictly newer
   release workflow; an older installed disabled image cannot accept this
   same-version profile as an update. Physical boot and rollback still
   require the owner's supervised test.

No actual stage/compose/profile/key executes merely by reading or committing
this source procedure. Every real output needs the independent exact review.
