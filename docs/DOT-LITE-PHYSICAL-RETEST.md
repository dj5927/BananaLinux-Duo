# Duo Lite core launch and transition retest

This is a short physical test procedure, not a result or a package compatibility claim.

## One consistent run
- Use the same game and RetroArch core, output route, volume, refresh rate, video and audio settings for each run. Do one first launch after boot and two repeat launches.
- Measure selection to the first fresh displayed game frame (completed display event, not process spawn or flip submission). During a run open the in-game Settings menu, change an ordinary setting, then close the menu; measure close to the first fresh gameplay frame and record any stale Settings flash.
- Quit the game; measure exit to the first usable launcher frame. Record audible sound delay separately from ALSA setup, close, and route reuse diagnostics. A muted or unavailable sound path is not a sound delay measurement.
- Keep all raw game file paths, save names, network identifiers, and user traces private. The RGDS reference estimate is useful context but not a controlled baseline or guaranteed target.

## Local update retest
Only use a package on its exact signed, eligible model/build/profile. The preceding unprofiled retest image has no offline update path. Back up saves and use the disposable external SD before enabling the private profile. Installation success, reboot to a usable new slot with unchanged disposable save, and a separate successful rollback preserving that save are distinct milestones. Software and archive checks do not establish physical boot/rollback.
