# Offline SM7750 audio inspection

Use a trusted extracted private image root and its two compiled Armada device trees. The reference kernel is 7.2.6. No access to a live device is needed.

    python3 -B audit.py ROOT DTC DUO.dtb PLUS.dtb > private-report.json
    python3 -B test-topology.py DTC DUO.dtb PLUS.dtb

DTC is the path to the device tree compiler used for the reference build. This fixture expects its DTS formatting. The audit resolves the speaker pair and headphone codec by phandle, checks the playback links and topology names, and records local hashes for PAS and audio files. It invokes modprobe only with --show-depends against the extracted root. It does not authorize hashes or load modules. Keep the report local.

Lab30 results for both models were 29 distinct module paths and 19 firmware paths. Both receipts enable GPU only. The initial device scan populates input and DRM but leaves /dev/snd empty. The session also directs ALSA to a null PCM. Changing the default PCM alone cannot produce audio.

The primary playback link is AW88166 left channel 1 and right channel 0. The quaternary link uses ES8326. Channel numbers are device-tree values. Do not infer gain or mixer values from them. This inspection does not establish calibration, codec startup, mixer routing, headphone switching or audible latency. It makes no changes to boot policy or firmware.

## Simulate the preload plan

Run in a disposable mount namespace after selecting the shared runtime view on a read-only lab SquashFS. Use the matching DTB, the independent private firmware identity record and the audit output.

    python3 -B offline.py ROOT DTB DTC PRIVATE_IDENTITY private-report.json

This runs the trusted extracted image's preflight function. The fixture supplies DT properties, an empty custom search path and a proposed GPU + PAS + audio record in process memory. Placeholder source fields are deliberately invalid for deployment. No activation file is created. Only dependency listing is allowed. The actual GPU-only receipt is checked again afterwards. This test does not authorize firmware or validate the license fields.

With Lab30, the combined plan resolved 13 explicitly requested modules on Duo and 14 on Lite Plus. This count includes display and input and excludes transitive dependencies. Both plans rejected a missing PAS prerequisite, a corrupt amplifier firmware hash and an incomplete kernel module inventory. The separate tools/duo-audio/test-sm7750-pcm.py fixture preserved the first frame and all 12,000 stereo frames on each of four file outputs. Physical audio is still disabled.
