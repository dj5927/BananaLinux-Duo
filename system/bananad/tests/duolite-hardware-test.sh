#!/bin/sh
# No device access: all absolute daemon paths are link-wrapped to a test root.
set -eu
here=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
w=$(mktemp -d)
trap 'rm -rf "$w"' EXIT HUP INT TERM
mkdir -p "$w"/etc/banana "$w"/run/banana/bt "$w"/proc/asound "$w"/sys/class/hwmon/hwmon0 "$w"/sys/bus/i2c/drivers/aw86927-haptics/3-005a
printf '%s\n' pwmfan > "$w"/sys/class/hwmon/hwmon0/name
printf %s original > "$w"/sys/class/hwmon/hwmon0/pwm1_floor
printf %s 'do not change' > "$w"/sys/class/hwmon/hwmon0/pwm1
printf %s 1 > "$w"/sys/bus/i2c/drivers/aw86927-haptics/3-005a/rumble_enabled
cat > "$w/helper" <<EOF
#!/bin/sh
if [ -e "$w/force-ucm-hang" ]; then sleep 30; else sleep .25; fi
[ ! -e "$w/force-ucm-failure" ]
EOF
chmod 700 "$w/helper"
"${CC:-cc}" -std=gnu11 -O2 -Wall -Wextra -Wno-unused-parameter -Werror -Wno-error=format-truncation \
    -DBANANA_DUOLITE_SHARED_AUDIO_TEST -DDUOLITE_ROUTE_HELPER=\""$w/helper"\" \
    -Wl,--wrap=fopen -Wl,--wrap=opendir -Wl,--wrap=open \
    -Wl,--wrap=access -Wl,--wrap=rename -Wl,--wrap=unlink -Wl,--wrap=lstat \
    "$here/duolite-hardware-test.c" -o "$w/test"
"$w/test" "$w"
# Exercise the actual shell transaction and independent saved volumes using
# fake amixer/alsaucm. Relocate the three literal roots before running.
base="$here/../../rootfs/usr/libexec/banana"
mkdir -p "$w/bin" "$w/data/banana"
sed "s|/run/banana|$w/run/banana|g; s|/usr/libexec/banana/volume-duolite|$w/volume-duolite|g" \
    "$base/duolite-audio" > "$w/duolite-audio"
sed "s|/data/banana|$w/data/banana|g" "$base/volume-duolite" > "$w/volume-duolite"
chmod 700 "$w/duolite-audio" "$w/volume-duolite"
cat > "$w/bin/amixer" <<'FIXTURE'
#!/bin/sh
printf 'amixer %s\n' "$*" >> "$DUO_TEST_DIR/audio.trace"
FIXTURE
cat > "$w/bin/alsaucm" <<'FIXTURE'
#!/bin/sh
printf 'alsaucm\n' >> "$DUO_TEST_DIR/audio.trace"
cp "$4" "$DUO_TEST_DIR/batch"
[ ! -e "$DUO_TEST_DIR/force-ucm-failure" ]
FIXTURE
chmod 700 "$w/bin/amixer" "$w/bin/alsaucm"
export DUO_TEST_DIR="$w"
PATH="$w/bin:$PATH"; export PATH
printf '%s\n' 55 > "$w/data/banana/volume-duolite-speaker"
printf '%s\n' 31 > "$w/data/banana/volume-duolite-headphones"
"$w/volume-duolite" 3 PCM mute-temporary
"$w/volume-duolite" 3 HP restore
[ "$(cat "$w/data/banana/volume-duolite-speaker")" = 55 ]
[ "$(cat "$w/data/banana/volume-duolite-headphones")" = 31 ]
"$w/volume-duolite" 3 HP set 30
[ "$(cat "$w/data/banana/volume-duolite-speaker")" = 55 ]
[ "$(cat "$w/data/banana/volume-duolite-headphones")" = 30 ]
rm -f "$w/audio.trace"
"$w/duolite-audio" 3 Hold Mic
! grep -q '^set _enadev Speaker$' "$w/batch"
[ "$(cat "$w/run/banana/duolite-audio-route")" = 'Hold Mic' ]
grep -q '^amixer .*SPK_L PCM Playback Volume' "$w/audio.trace"
grep -q '^amixer .*RX_RX0 Digital Volume' "$w/audio.trace"
[ "$(sed -n '7p' "$w/audio.trace")" = alsaucm ]
: > "$w/force-ucm-failure"
if "$w/duolite-audio" 3 Speaker Mic; then exit 1; fi
[ ! -e "$w/run/banana/duolite-audio-route" ]
[ "$(tail -n 2 "$w/audio.trace" | grep -c 'Speaker Switch 0')" = 2 ]
printf '%s\n' 'PASS actual helper: safe volumes before UCM, independent saved levels, temporary mute and failure cleanup'
