# Duo Lite external SD experiment · RPG14

Apply bananafront.patch to SAT13 menu-ui, systems.patch to its root tree and
mkxp-sdl.patch to a **separate** copy of its SDL2 tree with patch -p1 --fuzz=0.
Rebuild BananaFront and the private SDL2. Install run-mkxp-lite mode 0755 under
/usr/libexec/banana. The private test image uses /etc/banana/mkxp-lite-test
containing duolite-mkxp-test-v1 plus the existing Lite owner test gate.
Keep these out of qualified releases until real-device validation.

Reference dj5927/BananaLinux v0.8.0.41 c7fbeb2a728c99e79fb744cd1265351296e4b0c4.
RGDS update SHA256 acdb4f1f56cd1d73018ec80d871c59ef1618b4f7672ab64409964a16fe5c8a11.
Internal banana-rpg-runtime.squashfs SHA256 c3e8f2479190754c2aeb2215aa147e744fc98f4533bafba7f7b8200e8dd5e7cd.
Preserve assets, licenses and BUILD-SOURCES.txt for mkxp-z
b47047e10211821634a6a61ec4ff298c9a480a8b and local changes.
Under /usr/lib/banana/duolite-mkxp stage mkxp, assets, licenses, and common/lib
with the private SDL2 plus the following SONAMEs from the RPG package.
    libbsd.so.0
    libcrypt.so.1
    libedit.so.2
    libgmp.so.10
    libicudata.so.74
    libicuuc.so.74
    libmd.so.0
    libncursesw.so.6
    libphysfs.so.1
    libruby-3.2.so.3.2
    libtinfo.so.6
    libuchardet.so.0
    libyaml-0.so.2

Remove embedded RPATH/RUNPATH only on staged copies. Rebuild banana-mkxp-gif
against Lite SDL2_image and SDL2. Keep .41 mkxp-compat and supervisor.
These deltas require local inputs. No runtime binaries included.

Run python3 test-launch.py for fake hardware cases. From a clean image build
directory with menu-ui/assets run python3 path/to/mkxp-ui.py readback and
python3 path/to/audit.py readback. Use a trusted unpacked root and qemu-aarch64.
The 333 loader lists check dependencies only. Ruby 1.8 curses.so warns about
missing ncurses version metadata. Test extension binding, physical input,
upper flips, audio and save continuity before promotion.
