#!/bin/sh
set -eu
HERE=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
T=$1
# rcS requests C.UTF-8; verify the generated target glibc archive, not host locale.
python3 "$HERE/verify-utf8-locale.py" "$T" "${HOST_DIR:?}/bin/localedef"
owner_clean=0
if [ -n "${BR2_CONFIG:-}" ] && grep -qx 'BR2_BANANA_DUOLITE_OWNER_CLEAN_ROOT=y' "$BR2_CONFIG"; then
    owner_clean=1
    python3 "$HERE/owner-clean-stage.py" preflight "$T" "${BASE_DIR:?}" "$BR2_CONFIG"
elif [ -n "${BASE_DIR:-}" ] && [ -e "$BASE_DIR/.banana-duolite-owner-clean-build-v1" ]; then
    echo 'Do not reuse a marked owner-clean output directory for an ordinary image' >&2
    exit 1
fi
# The common RG DS overlay and old incremental outputs can contain board-specific disk utilities.
# Suppress them before any generated Duo image is built; never operate on live /data.
python3 "$HERE/prune-donor-storage.py" "$T"
# UCM creates merged mixer controls here; the immutable root must point into RAM.
mkdir -p "$T/usr/share/alsa/ucm2"
cp -a "$HERE/ucm2/." "$T/usr/share/alsa/ucm2/"
mkdir -p "$T/var/lib"
rm -rf "$T/var/lib/alsa"
ln -s /run/banana/alsa "$T/var/lib/alsa"
# Remove the obsolete app-mutating helper from incremental builds too.
rm -f "$T/usr/libexec/banana/portmaster-duolite-ui"
mkdir -p "$T/etc/banana" "$T/data" "$T/boot" "$T/run" "$T/usr/share/banana/duolite"
cp "$HERE/RELEASE" "$T/etc/banana/version"
echo duolite > "$T/etc/banana/board"
# The common RG DS template selects the unavailable native DuckStation.
# This only touches the immutable Lite template, never a user's card.
sed -i 's/^core\.psx = duckstation_sa$/core.psx = pcsx_rearmed/' "$T/etc/banana/settings.conf"
# Private Kairo-only stock PC-98 route. Do not edit card choices.
if grep -qx 'BR2_PACKAGE_LIBRETRO_KAIRO98=y' "${BR2_CONFIG:-/dev/null}"; then
    if ! grep -q '^core\.pc98 *=' "$T/etc/banana/settings.conf"; then
        printf 'core.pc98 = kairo98\n' >> "$T/etc/banana/settings.conf"
    else
        sed -i 's/^core\.pc98 *=.*/core.pc98 = kairo98/' "$T/etc/banana/settings.conf"
    fi
fi
# Fresh Lite profiles prefer BananaFront; launcher preflight determines
# whether it can run the selected core. Existing card choices are retained.
sed -i 's/^ra_frontend = auto$/ra_frontend = bananafront/' "$T/etc/banana/settings.conf"
# First launch and explicit RA reset seed only this immutable board template.
sh "$HERE/retroarch-menu-default.sh" "$T"
echo duolite-rgds-v1 > "$T/etc/banana/update-family"
# OTA stays closed during private beta qualification: public firmware rights and same-family
# physical A/B proof are outstanding. Do not bypass this with a card flag.
rm -f "$T/etc/banana/update-enabled"
case "$(cat "$HERE/RELEASE")" in
    *-beta[0-9]*|*-duo-beta.*) echo Beta ;;
    *) echo Alpha ;;
esac > "$T/etc/banana/stage"
echo "Duo Lite $(cat "$HERE/BUILD")" > "$T/etc/banana/build"
cp "$HERE/RELEASE" "$T/etc/banana/release"
python3 "$HERE/qualify-systems.py" \
    --common "$HERE/../../../system/rootfs/etc/banana/systems.conf" --target "$T" \
    --build-config "${BR2_CONFIG:-/dev/null}"
python3 "$HERE/qualify-ps1-cores.py" "$T"
# The Lite-only candidate delivers CPU-rendered frames to the existing RA
# owner. Do not advertise unsupported hardware rendering or scaling.
if [ -f "$T/etc/banana/swanstation-qualified" ]; then
    python3 "$HERE/swanstation-software-schema.py" "$T/usr/share/banana/swanstation-options.tsv"
fi
mkdir -p "$T/usr/share/libretro/autoconfig/sdl2" "$T/usr/share/libretro/autoconfig-one-stick/sdl2"
cp "$HERE/retroid-sdl2.cfg" "$T/usr/share/libretro/autoconfig/sdl2/retroid-duolite.cfg"
# N64 selects the one-stick directory. Keep the same face/d-pad/shoulder
# autoconfig there and suppress only the right stick's four directions.
sed '/^input_r_[xy]_/d' "$HERE/retroid-sdl2.cfg" > "$T/usr/share/libretro/autoconfig-one-stick/sdl2/retroid-duolite.cfg"
printf 'NAME="BananaOS"\nID=bananaos\nID_LIKE=buildroot\nVERSION="%s"\nHW_DEVICE="Retroid Pocket Duo Lite"\nPRETTY_NAME="BananaOS Duo Lite RGDS-based qualification"\n' \
    "$(cat "$HERE/RELEASE")" > "$T/usr/lib/os-release"
ln -sfn ../usr/lib/os-release "$T/etc/os-release"
ln -sfn data/roms "$T/roms"

# Device defaults; user overrides remain in /data/banana/bananad.conf.
cat >> "$T/etc/banana/bananad.conf" <<'EOF'

# Duo Lite: illuminate only while plugged in (charging / off / battery).
led_mode = charging
fan_profile = auto
rumble = yes
# Save the game and shut down after 30 minutes asleep on battery.
poweroff_after_sleep_minutes = 30
EOF

# tqftpserv needs a writable scratch directory on the read-only root image.
mkdir -p "$T/var/lib"
rm -rf "$T/var/lib/tqftpserv"
ln -s /run/banana/tqftpserv "$T/var/lib/tqftpserv"
# Pairings are packed to the data card by the Bluetooth helper; BlueZ and
# bluez-alsa operate on writable RAM directories while the root stays read-only.
for name in bluetooth bluealsa; do
    rm -rf "$T/var/lib/$name"
    ln -s "/run/banana/$name" "$T/var/lib/$name"
done
# DHCP writes here through the standard /etc/resolv.conf symlink.
ln -sfn ../run/resolv.conf "$T/etc/resolv.conf"

# Leave the RG DS-derived stock configuration alone except for the safe SSH default.
sed -i 's/^ssh *=.*/ssh = off/' "$T/etc/banana/settings.conf"
if [ "$owner_clean" = 1 ]; then
    python3 "$HERE/owner-clean-stage.py" prepare "$T" "$BASE_DIR" "$BR2_CONFIG"
    # Buildroot has already sanitized target RPATH; only the exact seven-SA
    # lane completes its 17 observed residual empty DT_RUNPATH tags and
    # checks the sole real eudev provider. Other owner-clean lanes are no-op.
    python3 "$HERE/gpu-sa-development/finalize-elf-providers.py" "$T" "$BASE_DIR" "$BR2_CONFIG" "$HOST_DIR/bin/patchelf"
    python3 "$HERE/check-board-root.py" "$T" --owner-clean
else
    python3 "$HERE/check-board-root.py" "$T"
fi
