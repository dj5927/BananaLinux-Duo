# Lite ARMSX2 home defaults

Apply defaults.patch with patch -p1 inside a disposable copy of the
private Exit41 Lite UI. Rebuild settings.cpp and relink banana-ui with
the original Lite flags. Run python3 -B test-defaults.py UI ROOT against
that source and a trusted extracted Lite root. No ROM or BIOS is needed.

Home defaults use emulator-defaults.conf. Game choices in the F menu
override them on the next launch. An explicit Auto clears that field at
the Lite override layer and leaves the underlying ARMSX2 profile in control.
The output dimensions remain game-specific. Native fast boot is excluded
because ELF titles have separate restrictions.

This checks the value lists and the real settings reader, including a
second game with no overrides. It does not press physical buttons,
exercise the UI file writer or start ARMSX2.

PS44 also registers the PS2 destination in the settings subpage table.
PS43 displayed a tile but did not reach the four rows through X. The
144 combinations alone missed that integration error.

Use bash test-home.sh ROOT.squashfs as root in a disposable x86-64
Ubuntu build VM with dynamic qemu-aarch64 and a trusted private Lite
image. The script uses a private mount namespace, read-only image and
temporary data. It presses X on the PS2 shelf, uses Down and Right
without selecting keys by name, closes with B and checks the actual
settings file. Restarting the UI and incrementing 1.5x to 2x also checks
persistence. Both Korean and English must pass. No physical input device,
game or BIOS is used. This is separate from the F-key evdev replay.
