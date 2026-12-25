#!/usr/bin/env bash
# Only on a disposable copy of the Lab46 root. Replace files without touching linked older slots.
set -euo pipefail
patchfile=$(realpath "$(dirname "$0")/startup.patch")
base=$(realpath "${1:?specify private Lab46 root}/usr/libexec/banana")
test "$base" != /usr/libexec/banana
cd "$base"
sha256sum -c - <<'SUM'
d39537320155c058d2ab866c12a7afb1a8f3cb907bd60748b785b813121f73b5  sm7750/shared-owner-runtime.py
bf26d20867f7341fdd760656b6491db5527aef228033f42345d654641b453bd3  duolite-launch-hardware
SUM
tmp=$(mktemp -d .launch.XXXXXX)
trap 'rm -rf -- "$tmp"' EXIT
patch --fuzz=0 -p1 -o "$tmp/runtime" < "$patchfile"
sed 's|python3 -I -B /usr/libexec/banana/sm7750/shared-owner-runtime.py|python3 -I -B -S /usr/libexec/banana/sm7750/shared-owner-runtime.py|' duolite-launch-hardware >"$tmp/hardware"
test "$(grep -c 'python3 -I -B -S ' "$tmp/hardware")" = 1
sh -n "$tmp/hardware"
echo "4914a506e12b63053a7e46b9e98acd8b01f8d24fe1923683049d6d58b3e0cc5e  $tmp/runtime" | sha256sum -c -
chmod --reference=sm7750/shared-owner-runtime.py "$tmp/runtime"
chmod --reference=duolite-launch-hardware "$tmp/hardware"
mv "$tmp/runtime" sm7750/shared-owner-runtime.py
mv "$tmp/hardware" duolite-launch-hardware
