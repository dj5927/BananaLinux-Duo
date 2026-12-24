#!/bin/sh
# Test actual bananad against fake sysfs/event files in a scratch chroot.
# No real /sys, input or card is visible. Run on Linux with user namespaces.
set -eu
HERE=$(CDPATH= cd -- "$(dirname "$0")/.." && pwd)
W=$(mktemp -d "${TMPDIR:-/tmp}/banana-resume-test.XXXXXX")
trap 'rm -rf -- "$W"' EXIT
R="$W/root"
mkdir -p "$R"
for p in usr dev/input proc sys/class/backlight sys/class/power_supply/battery     sys/class/rtc/rtc0 sys/power run/banana run/test data/banana/logs etc/banana tmp; do mkdir -p "$R/$p"; done
for p in bin sbin lib lib64; do ln -s "usr/$p" "$R/$p"; done
: > "$R/dev/null"
board=${1:-duolite}
case "$board" in duolite|rgds) ;; *) exit 2 ;; esac
printf '%s\n' "$board" > "$R/etc/banana/board"
cp "$HERE/../rootfs/etc/banana/bananad.conf" "$R/etc/banana/"
printf 'autosleep_minutes = 0\nsleep_check_hours = 0\n' > "$R/data/banana/bananad.conf"
printf 'void __wrap_sync(void) {}\n' > "$W/sync-stub.c"
cc -O2 -Wl,--wrap=sync "$HERE/bananad.c" "$W/sync-stub.c" -o "$R/bananad"
cc -O2 -o "$R/banana-ui" -x c - <<'C'
#include <signal.h>
#include <unistd.h>
#include <fcntl.h>
static void woke(int sig) {
    (void)sig; int fd=open("/run/test/ui-signals",O_WRONLY|O_CREAT|O_APPEND,0600);
    if(fd>=0){write(fd,"SIGUSR1\n",8);close(fd);}
}
int main(void){signal(SIGUSR1,woke);for(;;)pause();}
C
cat > "$R/fixture.sh" <<'SH'
#!/bin/sh
set -eu
echo Battery > /sys/class/power_supply/battery/type
echo Discharging > /sys/class/power_supply/battery/status
echo 50 > /sys/class/power_supply/battery/capacity
echo 's2idle [deep]' > /sys/power/mem_sleep
echo 0 > /sys/power/pm_async
: >/sys/class/rtc/rtc0/wakealarm
for b in backlight serial0-0; do mkdir "/sys/class/backlight/$b"; echo 255 >"/sys/class/backlight/$b/max_brightness"; echo 200 >"/sys/class/backlight/$b/brightness"; echo 0 >"/sys/class/backlight/$b/bl_power"; done
mkfifo /sys/power/state /dev/input/event0
exec 3<>/dev/input/event0
echo 0 > /run/test/lid
export BANANAD_TEST_LID=/run/test/lid BANANAD_TEST_KEYS=/run/test/keys
/banana-ui & u=$!
/bananad & bd=$!
trap 'kill "$bd" "$u" 2>/dev/null || :; wait "$bd" 2>/dev/null || :; wait "$u" 2>/dev/null || :' EXIT
for i in $(seq 100); do [ -f /run/banana/bananad-ready ] && break; sleep .03; done
test -f /run/banana/bananad-ready
echo 1 >/run/test/lid
python3 -c 'import struct,sys;sys.stdout.buffer.write(struct.pack("llHHi",0,0,5,0,1)+struct.pack("llHHi",0,0,0,0,0))' >&3
for i in $(seq 100); do [ "$(cat /proc/$bd/wchan 2>/dev/null)" = wait_for_partner ] && break; sleep .03; done
test "$(cat /sys/power/pm_async)" = 1
test "$(cat /sys/power/mem_sleep)" = 's2idle [deep]'
test "$(cat /sys/class/backlight/backlight/bl_power)" = 4
echo 0 >/run/test/lid
timeout 5 head -c3 /sys/power/state | grep -q mem
for i in $(seq 100); do grep -q 'awake (lid opened)' /data/banana/logs/sleep.log && break; sleep .03; done
if [ "$(cat /etc/banana/board)" = duolite ]; then
    grep -q 'resume-clock mode=s2idle \[deep\] attempt=1 rc=0 async=1' /data/banana/logs/sleep.log
    grep -q 'resume-phase.*dark=0.*backlight-ms=.*signal-rc=0' /data/banana/logs/sleep.log
    grep -q 'resume-backlight name=backlight.*rc=0' /data/banana/logs/sleep.log
    grep -q 'resume-backlight name=serial0-0.*rc=0' /data/banana/logs/sleep.log
else
    ! grep -q 'resume-clock\|resume-phase\|resume-backlight\|resume-post' /data/banana/logs/sleep.log
fi
grep -q SIGUSR1 /run/test/ui-signals
test "$(cat /sys/class/backlight/backlight/bl_power)" = 0
test "$(cat /sys/class/backlight/serial0-0/bl_power)" = 0
grep -E 'resume-|awake' /data/banana/logs/sleep.log
SH
unshare -Urmpf --mount-proc sh -eu -c '
root="$1"
mount --make-rprivate /
mount --bind /usr "$root/usr"
mount -o remount,bind,ro "$root/usr"
mount --bind /dev/null "$root/dev/null"
mount -t proc proc "$root/proc"
exec chroot "$root" /bin/sh /fixture.sh
' sh "$R"
