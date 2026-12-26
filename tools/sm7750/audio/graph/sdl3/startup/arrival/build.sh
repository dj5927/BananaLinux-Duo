set -eu
"$CC" -O2 -Wall -Werror -DPIC -fPIC -shared arrival.c -lasound -o libasound_module_pcm_arrival.so
