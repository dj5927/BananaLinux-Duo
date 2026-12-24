# Duo Lite Apps and tools: launch links vs installed runtime

This audit is about Apps/Tools/Ports entries on the new RG DS-derived **Duo
Lite**, not its game catalogue or Settings capability list. The inspected
alpha3 SD archive published for the private qualification run **51356086458**
was unchanged, never mounted or executed. Its gzip SHA-256 was
**9b166f6b0828e6dc8cef29fcbedfe1784d172db16c052b6c959918b8dfc75433**;
the GPT root-A UUID and its 143,495,168-byte SquashFS SHA-256 matched the
independent receipt (**368561fa9620a2e83708ee7bc25c43196a2450bc31891b898207bd4ae309de9f**).
Source comparison: delivered alpha3 **ba4c734d5325a64bd71a7146f72c50f0911676ca**,
alpha5-staged tree **98894d9ceb69384581908bf689efbe6920a2d018**.
No owner's data partition or installed apps were read.

| App / tool | Exact alpha3 root evidence | What the Apps UI should do |
| --- | --- | --- |
| Files | Registered internal BananaUI page (banana:files) plus its Files.app marker; BananaUI is AArch64. | Keep. It is not an extra installed emulator. |
| Bshare | Registered internal page plus its Bshare.app marker and the AArch64 banana-bshare helper. | Keep. File transfer itself was not tested. |
| Activity / Randomizer | Registered app markers, real wrappers and both separate AArch64 executables. | Keep. This audit does not claim physical display or input validation. |
| RetroArch | RetroArch.app, run-ra-menu wrapper and AArch64 RetroArch ELF are present and registered. | Keep. This does not imply every emulator/core is installed. |
| Peel 3DS (BananaOS) | The visible action was synthesized by Library regardless of its package. Its real 52-byte script calls peel-3ds library; that Python provisioner explicitly allows only RG DS/Plus. No Peel offline ZIP, pinned runtime, core or integrated Peel ELF was found in this root. | Hide this generated action on Duo Lite. Don't delete a user copy, change save paths, download a binary, or alter the RG DS/Plus convenience tile. |
| User-installed Store app tiles | Common run-store-app wrapper and real AArch64 **/bin/bash** are present. **/usr/bin/bash** is absent, so the old staging check omitted the stock storeapps registry row despite a working interpreter path. Library retains its legacy path for manually installed tiles. | Keep user app rows. A shell launcher and installed files are not a general promise of Adreno compatibility. The scoped companion registry fix checks both Bash paths. |
| Store catalog client / packaged apps | The Store client ELF and installed catalog are absent. The checked-in catalog has explicit RG DS/Plus device lists (including its PortMaster entry), no Lite entry and no Peel Store package. EasyCast 0.3.3's shared .sh tile persists but no package is staged or registered on this root. | Do not advertise Store availability, the shared EasyCast stub, or an RG DS-only package as ready to install on Lite. |
| PortMaster | Ports registry, Bash/Python 3.14 runtime, run-port, port-supervisor, controller/mod hook, audio shim and zip shim are present. No PortMaster.sh manager, manager tree, bundled port or system LÖVE executable in the immutable image. The scanner already discovers managers/ports only from card files and deduplicates the manager across SD1/SD2. | Keep the Ports entry and existing user ports. A support hook or icon is not the PortMaster installer; don't list a synthetic manager or claim it is bundled. |

The Peel fix applies to the one integrated Apps tile. An old managed copy with
the same filename remains deduplicated by the existing scanner and is never
read or removed; differently named user entries are preserved. This does not
add a new Peel backend, qualify it on Adreno, modify Nintendo 3DS game or
Settings rows, enable Store packages, or change OTA or boot behavior.

## Source fixture

Run from the alpha5 source checkout with an existing disposable scratch
directory; the test never launches a tile:

~~~sh
c++ -std=c++17 -Iui/src -o "$SCRATCH/duolite-app-tile-test" \
  ui/tests/duolite-app-tile-test.cpp ui/src/library.cpp ui/src/parental.cpp \
  ui/src/ctr_icon.cpp ui/src/psp_icon.cpp ui/src/json.cpp \
  ui/src/settings_defaults.cpp ui/src/lang.cpp ui/tests/library-test-image.cpp \
  -lz -lpthread
"$SCRATCH/duolite-app-tile-test" "$SCRATCH"
~~~

The fixture drives the actual Library scanner for both Apps grouping modes,
fresh and populated cards, and exact Lite/RG DS/RG DS Plus identifiers.
It checks built-in apps, privately installed custom entries, only one actual
PortMaster row, and the original RG DS/Plus integrated Peel tile.
