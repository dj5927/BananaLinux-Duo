# SM7750 private PSP transport

Run from an empty Linux scratch directory with U pointing at tools/sm7750/psp
and CXX set to an AArch64 g++ with static libraries.

~~~sh
"$CXX" -Wall -Werror -static "$U/probe99.cpp" -o probe99
python3 -B "$U/test99.py"
~~~

The supervisor must validate the game, trusted engine, private image and
device before calling launch. Pass the final executable directly. The caller
owns the returned child and control socket and must close both on exit.
The engine independently validates the DRM lease. The test substitutes
/dev/null for the inherited descriptor and uses the engine channel97.h
check under QEMU. It covers descriptor inheritance, parent PID, G/P/M
datagrams, rejected session fields and cleanup. It does not run PPSSPP,
acquire a display or enable the launcher in Lab98.
