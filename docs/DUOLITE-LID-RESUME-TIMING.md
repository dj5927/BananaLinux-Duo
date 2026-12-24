# Duo Lite lid resume: separate kernel from backlight and menu

User observes about 3 seconds from opening the lid to a visible screen
on alpha6, versus about 0.1 seconds on RG DS. The two supplied UI logs
contain gameplay returns and menu audio timing, not a kernel suspend or
lid-open wake timeline. No cause is measured yet. Do not disable deep sleep,
turn off lid safety, remove charger handling, suppress RTC battery checks
or bypass panel power sequencing to claim quicker wake.

Exact alpha6 daemon defaults mem_sleep=deep and fast_resume=yes; writes
pm_async=1 while no failure; retry fallback serializes devices and only
then tries s2idle. The ROCKNIX-derived kernel patch sets PM async off by
default, so actual sysfs state matters rather than assumptions. The
configured sleep path dims/pauses the complete game process tree, performs
pre hooks, enters /sys/power/state, checks RTC/battery plus actual lid state,
lights backlights and resumes the game or signals UI, then runs post hooks
in background. Backlight output name comes from actual sysfs. Lower
WL818S MCU backlight intentionally ramps from off in seven 10 ms intervals
to limit inrush, and has a 50 ms TX timeout. Upper DSI driver contains
25 ms and 120 ms initialization waits; lower bridge/panel has additional
power sequencing. None is proven faulty or safe to shorten.

The existing awake log's timer starts after the state write has returned
and RTC/lid classification. The new Lite-only observational lines in
/data/banana/logs/sleep.log make the missing intervals explicit:

- resume-clock: actual selected mem_sleep text, attempt, result, pm_async,
  kernel-active-ms (MONOTONIC between immediately before and after state
  write: entry plus exit awake processing, not hardware wake-only time),
  boottime-ms (same interval including sleep). No successful sleep claim
  if the write failed. A charger-only dark wait has no-mem-write if no
  suspend was attempted.
- resume-phase: monotonic time when sysfs state write returned, RTC cleanup,
  classify time, dark-wait indicator, total synchronous backlight requests,
  process resume and monotonic UI signal timestamp/result. For a charger or
  suspend-failure wait after an earlier state attempt, classification time
  can include that intentional wait; don't interpret it as kernel resume.
- resume-backlight: individual sysfs bl_power write duration and return
  code for each device, not proof of a visible photon.
- resume-post: undim, background dispatch and one-panel policy timings.

The UI can correlate its first redraw/present diagnostics with monotonic
ui-signal-ms. User-supplied measured lid-open-to-visible duration is still
necessary; kernel-active-ms includes both entry and exit so compare the
kernel dmesg suspend/resume summaries to separate them. Existing
sleep_debug=yes in /data/banana/bananad.conf enables the 90-timing hook and
sleep-devices.log if pm_print_times is present. Lite linux-banana.fragment
sets CONFIG_PM_DEBUG=y just like RG DS; check the actual kernel sysfs,
not just the donor base config. Use the existing optional trace only
while diagnosing. No kernel change here.

Test: actual bananad compiled using host GCC and AArch64 Bootlin. The
reproducible fixture uses a user/mount/PID namespace and scratch chroot,
fake sysfs and evdev FIFO, no physical device or card. Both Lite and RG DS
routes passed deep + async, darkness, lid opening, UI SIGUSR1 and restored
two fake backlights; Lite timing records appeared, RG DS had none.
Fixture times are not hardware latency. No sleep settings defaults,
wake ordering, panel power delay, game pause/resume, RTC or audio policy
are changed. No firmware built or device touched.

    sh system/bananad/tests/duolite-resume-trace-test.sh duolite
    sh system/bananad/tests/duolite-resume-trace-test.sh rgds

For overnight battery: unplug charger first, record time and battery
percentage before closing and after opening, retrieve sleep.log and its
rotated .1 if present (and sleep-devices.log only if debug enabled).
The charger intentionally uses dark/awake mode to retain charge LED;
that result must not be confused with battery deep standby.
