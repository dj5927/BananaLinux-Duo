#!/bin/bash
set -eu
ulimit -c 0
ulimit -f 16384
python3 -B graph.py "$1" "$2" aligned --menu --prime
