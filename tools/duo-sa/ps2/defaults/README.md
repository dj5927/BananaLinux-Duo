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
