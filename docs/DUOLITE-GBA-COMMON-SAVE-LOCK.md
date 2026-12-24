# Common GBA raw save lock (source candidate)
Follow-up to PS1/GBADS save safety tree 842a1796a55ecd25b35b6c6ee7eebee881bac3a0.
Apply after that exact candidate; no package/source graph change.

Exact existing native GBADS C transaction uses /data/saves/gba/.gbads-native.lock.
Lite's two admitted GBA raw-save cores gpsp/mGBA now use that same advisory
lock over their RetroArch or BananaFront session, instead of an unrelated
second lock. The common runner acquires one high inherited FD before
config/save work and verifies it on handoff to BananaFront; BananaFront
does not reacquire when inherited. A separately admitted direct BananaFront
route acquires once. The descriptor is rechecked immediately before the
existing raw save guard (PS1 similarly rechecks its own descriptor).
Native GBADS transaction code and canonical save naming unchanged.

Only existing mounted data root's saves/gba directory may be created,
without symlink ancestors; no save/state copied, migrated, removed or
overwritten by this helper. Any exact unresolved GBADS recovery/next file
is refused without deleting it. Same-system raw SRAM format/path and
frontend/core-specific state paths remain as before. RGDS legacy
migration behavior unchanged. SM models remain denied by existing
native owner gate; no new hardware, engine, user data or runtime activation.
External noncooperating writers/direct executable invocations are outside
advisory lock protection; actual model-runtime/physical gate remains needed.

Actual exact native C gbads_tx_open/commit synthetic fixture compiled:
RA/BananaFront lock excludes GBADS C writer; C writer excludes both launch
routes; release lets next writer reopen; actual C 512-byte commit survives
handoff. Both gpsp/mGBA exact RA→BF script blocks pass same high descriptor,
owner and UTF-8 path; FDs 3/4 reuse tested. Wrong core/inode, symlink and
all three recovery files denied, original synthetic bytes preserved.
Four new GBA tests, six PS1 regression tests, eight unchanged RGDS raw
launcher tests pass. No engine, real ROM/state/user save, display or
firmware execution. No public bundle or OTA.
