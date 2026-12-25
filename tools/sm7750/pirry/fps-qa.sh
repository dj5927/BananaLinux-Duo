#!/bin/bash
set -eu
"$1" -Wall -Werror -O2 -std=c++11 fps-test.cpp -o fps-test
timeout 15 python3 -B fps-test.py "$2" qemu-aarch64 -L "$3" ./fps-test
