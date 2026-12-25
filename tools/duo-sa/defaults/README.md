# Lite standalone home settings

On a private Exit41 Lite UI tree, apply ../ps2/defaults/defaults.patch
then sa-defaults.patch with patch -p1. Rebuild settings.cpp and relink the
UI with the Lite flags. The changes only apply when the corresponding
native engine is admitted by the Lite image. Stock RGDS settings and
unqualified routes keep their original paths.

Use X on the platform tile and change rows with the direction pad.
Defaults are used on the next launch. The F menu still edits per-game
overrides. The PSP and Dreamcast pages use the lite_profile reader.
Saturn uses the Pirry mapping where the stored value 3 means original
resolution, 2 means 2x, and 1 means 4x. No performance preset is forced.

From a disposable Ubuntu x86-64 build VM as root, run bash test-menu.sh
ROOT.squashfs with a trusted private Lite root and dynamic qemu-aarch64.
It navigates four home pages using only X, Down, Right and B. The real
settings file is read by the launcher modules in a temporary directory.
It checks the PSP INI, Dreamcast arguments and Saturn and PS2 choices in
both languages. Run ../ps2/defaults/test-home.sh separately for restart.
No emulators, physical controls or live device files are involved.
The private SA45 receipt hashes the same diff with three context lines (diff -U3 with labels a/src/settings.cpp and b/src/settings.cpp). The one-line context patch here reproduces the identical source.
