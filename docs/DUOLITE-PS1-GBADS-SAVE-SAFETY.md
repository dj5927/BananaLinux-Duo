# Native standalone shared-save safety candidate (not activation)
Exact base 1792409a6a1861f51a97cd90202e0f86632bb0f3,
tree 2ba885a8e96a6446b72c94ffc1577bace61d3441.

## PS1 cooperative lock
Lite's existing PCSX-ReARMed and qualified SwanStation paths both share
the canonical /data/saves/psx/<basename>.srm first raw 128 KiB card,
separate /data/states/psx/<core>/ and state restore SRAM protection.
The actual wrapper now acquires .banana-psx-save.lock in the canonical
save directory before config/ROM launch; no truncate/delete, symlink,
foreign core/system or fallback. Re-exec with inherited high (>=64) FD
preserves exact game args and menu-host owner; FD3/4 command pipes cannot
replace it. The wrapper holds the same open description through child
exit and journal recovery. Existing RA --menu and RGDS/Plus routes
are unchanged; arbitrary external writers/direct RetroArch executable
remain noncooperating and are not made safe by advisory flock.
Future native legacy DuckStation must acquire the same lock before
snapshot/valid raw-card stage and witnessed orderly CAS/fsync/replace
commit; never a second lock file, automatic import or guessed card.
The existing future transaction module remains inactive. No native
DuckStation launch/runtime or SM7750 owner activation is added.

## GBADS native-only state safety
Pinned 2b7130a3 source's normal user state load already calls
emu_state_load_mem(... SAVESTATE_RTC) without SAVESTATE_SAVEDATA, and
current canonical raw-save transaction adapter remains unchanged.
New native compile-only guard disables launch auto-resume after global
and per-game config, removes only the unavailable native auto-load row,
and refuses arbitrary startup state/script and unverified patch-handoff
without deleting it. Explicit manual own current-title quick/slot
paths require a regular single-linked file, canonical realpath, GBADS
extension tag and exact current ROM CRC before state load. State files
from other engines or ROMs preserved, not interpreted. Existing RGDS
and original GBADS menu style untouched; native runtime entry remains
compile-only until owner and physical proof. Native automatic resume
and patch-handoff may return only with canonical SRAM generation proof
under the common GBA lock; all GBA launchers must cooperate first.

## Bounded verification
Actual exact upstream GBADS game.c blob 103c4c121d0187851dc832c6bfe1b1ea3c2d05c8,
existing canonical-save patch then new native state guard patch applied
with zero fuzz. Actual extracted C helpers compiled and disposable
canonical/private-state/auto-load/tag/CRC/symlink/hardlink cases passed.
Actual PS1 lock helper + existing raw transaction, synthetic raw cards,
exact launcher block re-exec/FD3/4 reuse, competing same lock/invalid
route, same-second same-size changed canonical bytes and preserved
working card fixtures passed (six new tests); nine existing PS1 storage,
eight existing transaction, five RGDS route and Lite launcher/journal
fixtures passed. No game/emulator/physical display, user save, target
install, updater or firmware execution was performed.
