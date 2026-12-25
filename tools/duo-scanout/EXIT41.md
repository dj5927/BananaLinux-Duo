# Game return log limits

The UI reads a maximum of 16 KiB for its launcher preview. The Lite
RetroArch normal exit path looks only at the last 64 KiB of the verbose
log for up to four ALSA shutdown timings. Earlier messages can be absent
from the summary. The original log, error handling and save synchronization
are unchanged. An unsuccessful launch can still search the full error log.

Build ui/tests/launcher-log-test.cpp as C++17. From a trusted Linux fixture
with qemu-aarch64 installed, run test-ra-exit.py with the target root and
its usr/libexec/banana/run-retroarch as arguments. The test executes the
launcher snippet with target BusyBox applets and synthetic logs. It never
starts a game. Use the same machine and log size when comparing results.

After a Lite RetroArch exit, before the next game replaces the log, run
python3 ra-exit.py /data/banana/logs/game.log. The report is local and
contains no log text. It expects three ordered phase stamps with a single
exit status in the last 64 KiB. Linux uptime has 10 ms resolution here.
cleanup_before_sync_ms includes launcher cleanup after the emulator exits.
sync_ms is elapsed time around the final sync, including shell overhead.
Neither metric covers the earlier in-game exit sequence or home redraw.
A zero interval may be below clock resolution. Missing records are unknown.
Run test-ra-report.py to check the parser.
