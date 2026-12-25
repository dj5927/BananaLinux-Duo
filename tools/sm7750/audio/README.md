# Offline SM7750 audio inspection

Use a trusted extracted private image root and its two compiled Armada device trees. The reference kernel is 7.2.6. No access to a live device is needed.

    python3 -B audit.py ROOT DTC DUO.dtb PLUS.dtb > private-report.json
    python3 -B test-topology.py DTC DUO.dtb PLUS.dtb

DTC is the path to the device tree compiler used for the reference build. This fixture expects its DTS formatting. The audit resolves the speaker pair and headphone codec by phandle, checks the playback links and topology names, and records local hashes for PAS and audio files. It invokes modprobe only with --show-depends against the extracted root. It does not authorize hashes or load modules. Keep the report local.

Lab30 results for both models were 29 distinct module paths and 19 firmware paths. Both receipts enable GPU only. The initial device scan populates input and DRM but leaves /dev/snd empty. The session also directs ALSA to a null PCM. Changing the default PCM alone cannot produce audio.

The primary playback link is AW88166 left channel 1 and right channel 0. The quaternary link uses ES8326. Channel numbers are device-tree values. Do not infer gain or mixer values from them. This inspection does not establish calibration, codec startup, mixer routing, headphone switching or audible latency. It makes no changes to boot policy or firmware.
