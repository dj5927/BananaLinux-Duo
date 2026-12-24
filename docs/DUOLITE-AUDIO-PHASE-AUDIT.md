# SM6125 Duo Lite: audio phase audit for next physical test

## Evidence boundary

The actual Alpha6 menu log has ALSA setup 726–1051 ms and close
1393–1624 ms, while open is 1–23 ms and explicit drop is nearly zero.
Guest quit-to-exit totals are 1482/1685/1656 ms; these are not guest
ALSA timings. The supplied UI logs do not include kernel amp/APR messages.
The earlier ownership patch now logs menu hw_free separately and BF/RA
audio close. Physical timing remains to be measured.

The board pins ROCKNIX
[21d9dc6759cc3016c2e2e7244574c0e6a5a6bcd8](https://github.com/ROCKNIX/distribution/tree/21d9dc6759cc3016c2e2e7244574c0e6a5a6bcd8/projects/ROCKNIX/devices/SM6115).
Its kernel recipe and Lite SOURCES both pin Linux 7.3.5 and archive SHA256
8f293f83d54f0b7b9be56863ebc5e4ea79d73e530b4ae55c572be97ef39f0990.
Individual source files were fetched from the stable v7.3.5 tag, not
the entire tarball. No local Lite patch changes aw88166.c/.h,
q6adm.c or i2c-qcom-geni.c. Board patch 0010 applies to exact q6asm
sources and adds queue/ring resets; it does not remove DSP teardown.

Verified SHA256 of the fetched stable
[aw88166.c](https://github.com/gregkh/linux/blob/v7.3.5/sound/soc/codecs/aw88166.c):
ce0295533a465ac6a7af67ff3c00a31cdad36ec5b5bc19e63917ed5c8f923db8.
[aw88166.h](https://github.com/gregkh/linux/blob/v7.3.5/sound/soc/codecs/aw88166.h):
2368e980ab963dcabed34d39dad2655cf68b84145efb9f4902af1648a204b6fc.
Exact donor and local speaker UCM section, both AW88166 DT nodes and
MI2S clock-off patch 0045 compare byte-identical. Headphone/mic UCM
is intentionally adapted. No proprietary firmware was downloaded or
parsed. Verified alpha5 SquashFS directory metadata lists the bundled
AW ACF container at 144920 bytes; this is not selected DSP-section size.

## Strong leads, not confirmed physical causality

1. Speaker PCM0 is MultiMedia1 -> PRIMARY_MI2S_RX -> AW88166 x2.
   Both actual DT amps set 'awinic,sync-flag'. In the exact driver
   aw88166_start passes phase_sync into aw88166_dev_fw_update's
   force_up_en (not the full-fw argument). Even an unchanged profile
   therefore synchronously rewrites registers and DSP config in DAPM
   PRE_PMU, before queue_delayed_work starts the amp. This is a
   credible source of recurring startup time. Removing sync-flag
   would alter dual-amp phase behavior and is not qualified.
2. In POST_PMD, aw88166_stop mutes, sleeps 4ms and 1ms, then reads
   SYSINT. PLLI bit0, CLKI bit4, NOCLKI bit5 cause the error
   'pa stop check fail' and full DSP firmware/config rewriting on
   each affected amp. This is a credible large recurring close cost.
   Do not suppress hardware fault recovery; a deliberate clock-off
   and genuine fault share those bits. Actual trace must establish
   when this happens relative to Q6 shutdown and hw_free/close.
3. Both config and firmware are written synchronously in 128-byte
   I2C chunks. Exact SM6125 parent i2c1 and local/ROCKNIX overlay do
   not set clock-frequency. The [GENI I2C driver](https://github.com/gregkh/linux/blob/v7.3.5/drivers/i2c/busses/i2c-qcom-geni.c)
   defaults to standard 100 kHz absent that property. The bus also
   contains AW86927 haptics. Even ignoring addressing and bus overhead,
   each payload byte costs >=9 clocks. 0.8s/1.5s could contain only
   ~8.9/16.7 KB aggregate payload at 100 kHz. Actual DSP section
   lengths are logged by the driver and must be observed. A faster
   bus requires amp/haptic electrical capability and board validation;
   do not choose 400 kHz based on this calculation.
4. Default amp fade uses step=64, mute=1023, fade-in=100us,
   fade-out=500us. At full span, ~16–17 step sleeps per amp are
   ~1.6/8.5ms, plus I2C. Not the source of a fixed 1.5s by itself.
   User-configured mixer values could differ; do not change them.
5. [ASoC](https://github.com/gregkh/linux/blob/v7.3.5/sound/soc/soc-core.c)
   default pmdown_time is 5000ms; [DAPM](https://github.com/gregkh/linux/blob/v7.3.5/sound/soc/soc-dapm.c)
   queues delayed work only when a component opts into pmdown.
   AW88166 does not set use_pmdown_time. Never equate a queued 5000ms
   delayed pop guard with synchronous 1.5s close. DPCM hw_free and
   close issue separate stream events. Machine clock-off patch 0045
   preserves reference-counted primary MI2S clock shutdown; no
   power-policy changes proposed.
6. [Q6 ASM prepare](https://github.com/gregkh/linux/blob/v7.3.5/sound/soc/qcom/qdsp6/q6asm-dai.c)
   closes/unmaps a running DSP stream and closes routing, then maps,
   opens and routes it anew. The previous BF menu's drop + prepare on
   every open/resume could force these operations for no benefit.
   The prior beta audio patch already removes those ordinary menu
   resets. [ADM](https://github.com/gregkh/linux/blob/v7.3.5/sound/soc/qcom/qdsp6/q6adm.c)
   command timeout=1000ms, [AFE](https://github.com/gregkh/linux/blob/v7.3.5/sound/soc/qcom/qdsp6/q6afe.c)
   timeout=3000ms, ASM waits=5*HZ. A timeout prints an error;
   timings alone do not prove one occurred. EQ extplug close is just
   freeing its state; ALSA 1.2.15.3 close invokes underlying
   hw_free and native backend close. Do not disable EQ by default.

## Next physical test

The exact kernel has CONFIG_DYNAMIC_DEBUG, CONFIG_DEBUG_FS,
CONFIG_PRINTK_TIME=y; CONFIG_FTRACE is off. No kernel rebuild or raw
hardware writes are needed to gather these leads with the optional
device-local helper, installed only as a command and not invoked by boot.
On a verified Lite with beta source integration, explicitly invoke:

    /usr/libexec/banana/duolite-audio-evidence trace-on

This enables only existing selected dynamic debug messages (amp profile,
section lengths, start success, DPCM hw_free/close); reboot resets them.
No PCM, I2C, mixer, power, firmware or network commands are used.
Run one ordinary speaker game launch and quit, then one ordinary menu
return/first cue, and separately repeat with wired headphones if desired.
Do not repeatedly loop launches while collecting. For each test, note
which route and gather the UI/BF/RA timing lines and:

    /usr/libexec/banana/duolite-audio-evidence capture

Capture outputs only route class and bounded selected audio kernel
messages, not raw config, network identifiers or arbitrary logs.
Compare event order and relative timing; suspend can shift kernel/UI
monotonic time origins, so do not compare timestamps across sleep
without aligning them. If speaker traces show a stop error flag and
firmware/config writes spanning close, confirm amp recovery as the
bottleneck; if no such event, look at Q6 timeout messages and the
hw_free/close split. If headphone route is much faster, that is
further discriminating evidence, not a recommendation to disable amps.

No second performance change is justified until that trace. Keeping
PCM open across games would need an independently qualified shared
playback owner, latency, jack, wake and power tests. The helper is
only diagnostics and has a regular-file fixture; actual device flags,
kernel logs, audibility and electrical behavior remain unverified.
