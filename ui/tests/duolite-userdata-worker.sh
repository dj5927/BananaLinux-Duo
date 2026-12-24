#!/bin/sh
# Actual host headless Settings; all child statuses use a scratch run directory.
set -eu
HERE=$(cd "$(dirname "$0")/.." && pwd)
T=$(mktemp -d)
trap 'rm -rf "$T"' EXIT
mkdir "$T/run" "$T/data" "$T/roms"
printf 'language = ko\n' >"$T/data/settings.conf"
printf '[nds]\nname = Nintendo DS\nalways = yes\n' >"$T/systems.conf"
export BANANA_RUN="$T/run" BANANA_BOARD=duolite
export BANANA_USERDATA_HELPER="$T/worker"
export USERDATA_SCENARIO=ok
cat >"$T/worker" <<'EOF'
#!/bin/sh
echo "$*" >>"$BANANA_RUN/log"
case "$USERDATA_SCENARIO:$1" in
exit:probe) exit 7;;
silent:probe) exit 0;;
failed:probe) printf 'failed: fixture failure\n' >"$BANANA_RUN/userdata-status"; exit 1;;
probe-timeout:probe) exec sleep 5;;
*:probe)
   printf 'fixture-token\n' >"$BANANA_RUN/userdata-token"
   printf 'ready Fixture archive\n' >"$BANANA_RUN/userdata-status"
   ;;
*:run)
   printf 'ready stale-probe\n' >"$BANANA_RUN/userdata-status"
   sleep .25
   printf 'copying\n' >"$BANANA_RUN/userdata-status"
   sleep 1.2
   printf 'done %s\n' "$2" >"$BANANA_RUN/userdata-status"
   ;;
esac
EOF
chmod 755 "$T/worker"
ui() {
    timeout 10 "$HERE/banana-ui" --headless "$T/test-" --size "$size" --assets "$HERE/assets/rnds"         --splash "$HERE/assets/splash" --banana "$HERE/assets/banana" --systems "$T/systems.conf"         --roms "$T/roms" --data "$T/data" --script "$1" 2>"$T/ui.log" ||
        { cat "$T/ui.log" >&2; return 1; }
}
has() { grep -F "$1" "$T/ui.log" >/dev/null || { cat "$T/ui.log" >&2; return 1; }; }
for size in 640x480 1024x768; do
    open='settingssection System; settingskey userdata_backup; press a'
    BANANA_USERDATA_HELPER="$T/absent" ui "$open; upstate; press b"
    has 'failed: The settings helper is unavailable.'
    for USERDATA_SCENARIO in exit silent failed; do
        ui "$open; sleep 600; upstate; press b"
        case "$USERDATA_SCENARIO" in
            failed) has 'failed: fixture failure';;
            *) has 'failed: The settings operation ended without a result.';;
        esac
    done
    USERDATA_SCENARIO=probe-timeout
    ui "$open; sleep 100; wait 16000; upstate; sleep 650; upstate; press b"
    has 'failed: The settings check timed out before starting.'
    USERDATA_SCENARIO=ok
    : >"$T/run/log"
    ui "$open; sleep 600; upstate; press right; press a; sleep 600; upstate; press b; press a; wait 46000; upstate; sleep 1000; upstate; press b"
    has 'status "ready Fixture archive"'
    has 'status "copying"'
    has 'status "slow"'
    has 'status "done backup"'
    test "$(grep -c '^run backup fixture-token$' "$T/run/log")" = 1
    echo "PASS Duo Lite userdata worker missing, failed, no receipt, probe timeout and active write allowed ($size)"
done
