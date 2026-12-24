# Duo Lite game launch and pause-menu seam

Base: RG DS / RG DS Plus BananaOS `v0.8.0.41`
(`c7fbeb2a728c99e79fb744cd1265351296e4b0c4`). The native display
geometry and lease checks are supplied by the separate Duo Lite display
adapter. No connector or framebuffer assumptions belong in the menu model.

- The common launchers still choose and prepare the effective core, per-game
  profile, quick resume and save paths. The final Duo RetroArch append layer
  has display/input settings only. The explicit RetroArch app remains separate.
- The Duo board must install the actual RetroArch executable, not stack the
  old independent wrapper on it. The SDL map is the known-good board asset
  `/usr/share/banana/portmaster/gamecontrollerdb-duolite.txt`.
- Duo BananaFront is currently explicit selection only, on the tested-family
  bundled 2D candidate list. A valid top lease, command/reply FIFOs and
  portrait preflight are required before game start. Use RetroArch if the
  BananaFront preflight does not qualify. Reject a broken inherited lease;
  do not replay a game after any frontend has started it.
- BananaFront consumes its own physical F/F+X and receives an idempotent
  open command for the lower Settings tile. RetroArch reports its own route
  on the current session's FIFO, then uses the OS menu host after a bounded
  pause acknowledgement. No automatic switch to RetroArch's menu on
  timeout. Advanced is explicit and unavailable under parental controls.
- The OS RetroArch host links the same pinned patched .41 BananaFront menu
  source, not a separately downloaded renderer. This is enabled only in the
  Duo board package with BananaFront. Native standalone menu paths retain
  their own protocols.

## Verification

`python3 system/tests/duolite-launch-seam-test.py` exercises the actual
launchers using disposable files and hardware/final-process stubs.
`python3 system/tests/raw-console-save-launchers-test.py` verifies common
legacy and scoped save behavior. `python3 ui/tests/duo-game-menu-test.py`
runs the route/physical-input-ownership checks. Pass `--bananafront`
with the fully patched BananaFront source tree (after
`make host build/host/testcore.so`) for a real frontend/command FIFO and
rendered-menu smoke. `python3 ui/tests/duo-game-menu-host-test.py <patched
BananaFront src>` compiles the actual OS host and tests child process,
command acknowledgements, cancellation and mocked display handoff.
These checks are not a physical panel, pad or audio validation.

