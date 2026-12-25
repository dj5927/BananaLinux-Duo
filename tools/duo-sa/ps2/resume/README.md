# PS2 lower menu resume after a delayed state operation

The UI waits six seconds for resume. Saving and loading can keep the bridge busy longer. Output19 ignored a matching late success once recovery started. A second resume request during a pending resume also received BUSY while the eventual result retained the old token. Both failures were reproduced with fixtures.

Apply resume.patch with patch -p1 --fuzz=0 at the private Output19 work directory containing menu-ui and root. Rebuild BananaFront, install the launcher with its existing executable mode and regenerate the image receipt. Never modify a mounted device to apply this patch.

The UI now accepts a late success only for the current, actually sent resume token while in recovery. A newer resume during an existing resume updates the response token without touching the VM request, sequence number or deadline. A failed resume still requires explicit recovery. Save, load and speed changes are never replayed.

Run these checks from the work directory, setting TEST to this directory. Use only trusted launcher sources. Keep assertions enabled.

    g++ -std=c++17 -I menu-ui/src "$TEST/test-late.cpp" -o test-late
    ./test-late
    python3 -B "$TEST/test-bridge.py" root/usr/libexec/banana/run-owner-armsx2

The five UI cases cover unsent, late, superseded, child exit and refused replies. The five bridge cases cover save, load, fast forward, pause and direct resume. The controller fixture sets pause readiness explicitly. These tests do not measure physical button release or prove the controller is isolated on hardware.
