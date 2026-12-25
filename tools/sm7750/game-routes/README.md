# SM7750 shared owner-test RetroArch routes

Only for the private external SD prototype. The public root alone cannot enable the owner session. No generic display lease or native app fallback. BananaFront checks both the library and resolved command, requires the protected owner session, creates the control FIFO, and checks an exclusive upper connector, CRTC and primary plane. The lower panel stays with BananaFront.

On an expendable copy of the Lab29 root with the private session helper and existing AArch64 cores, run stage.py ROOT RGDS_SYSTEMS_CONF once using BananaLinux reference c7fbeb2a728c99e79fb744cd1265351296e4b0c4. Discard the copy on any staging failure. PICO-8 uses Fake-08. Keep the private FBNeo hiscore.dat from the verified Lite Output19 tree (SHA256 deca028a77b42b6014b0d0ca2fa21eeb17f9122edb8fa800ebad230552771bae) under usr/share/banana/fbneo.

Run python3 test_routes.py ROOT ui/src against trusted local inputs. The fixture mocks owner admission, compiles the UI gate on the host and exercises the staged shell function. Each gate must accept exactly 25 out of 528 pairs across 21 systems. This does not exercise KMS, controller focus, audio or hardware.

Lab30 A uses the private UI with these route changes. The public UI also retains the separate Lite Kyuhachi path. B is Lab29 A and keeps the older launch restriction. Both slots use a shared fixed 2 GiB exFAT data volume. Local readback and simulated fallback are not physical boot qualification. Audio remains muted. Do not publish firmware or advertise OTA availability.
