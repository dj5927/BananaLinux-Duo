#!/bin/bash
# Called only by the exact trusted main workflow after source staging.
set -Eeuo pipefail
umask 077
intent="$1"; work="$2"; commit="$3"
[[ "$intent" == seven-sa-source-metadata || "$intent" == seven-sa-legal-witness || "$intent" == seven-sa-integrated-rootfs-only ]]
[[ "$commit" =~ ^[0-9a-f]{40}$ && $(id -u) != 0 ]]
src="$work/source"; br="$work/buildroot"; out="$work/out"; gate="$src/tools/duolite/gpu-sa-seven-gate.py"; cache="$work/armsx2-source-cache"
clean_env=(PATH=/usr/bin:/bin HOME="$work/home" TMPDIR="$work/tmp" LC_ALL=C.UTF-8 TZ=UTC GIT_CONFIG_NOSYSTEM=1 GIT_CONFIG_GLOBAL=/dev/null GIT_TERMINAL_PROMPT=0 GIT_ASKPASS=/bin/false SSH_ASKPASS=/bin/false GIT_ALLOW_PROTOCOL=https WGETRC="$work/wgetrc" XDG_CACHE_HOME="$work/cache" CCACHE_DIR="$work/ccache" CCACHE_DISABLE=1)
clean() { env -i "${clean_env[@]}" "$@"; }
uid=$(id -u); gid=$(id -g); oldns=$(readlink /proc/self/ns/net)
offline() { sudo -n /usr/bin/unshare --net /usr/bin/setpriv --reuid="$uid" --regid="$gid" --clear-groups --no-new-privs /usr/bin/env -i "${clean_env[@]}" "$@"; }
[[ -f "$work/wgetrc" && ! -L "$work/wgetrc" && -O "$work/wgetrc" && $(stat -c %a "$work/wgetrc") = 600 && ! -s "$work/wgetrc" ]]
if [[ "$intent" == seven-sa-integrated-rootfs-only ]]; then
    clean python3 -B "$gate" admission "$work"
    (( $(df -Pk "$work" | awk 'NR==2{print $4}') >= 80*1024*1024 ))
    llvm="$work/llvm17-host-debs"; mkdir -m 700 "$llvm"; v='1:17.0.6-9ubuntu1'
    pkgs=(clang-17 lld-17 llvm-17 libclang-common-17-dev libclang-cpp17t64 libclang1-17t64 libllvm17t64 llvm-17-linker-tools llvm-17-runtime)
    (cd "$llvm"; apt-get download "${pkgs[@]/%/=$v}"
      for p in "${pkgs[@]}"; do
        new="${p}_17.0.6-9ubuntu1_amd64.deb"
        for epoch in '1%3a' '1%3A' '1:'; do old="${p}_${epoch}17.0.6-9ubuntu1_amd64.deb"; if [[ -f "$old" && ! -L "$old" ]]; then [[ ! -e "$new" ]] && mv -- "$old" "$new"; fi; done
      done)
    check="$src/buildroot/package/banana-armsx2/verify-clang17-host.py"
    clean python3 -B "$check" debs "$llvm"; sudo apt-get install -y --no-install-recommends "$llvm"/*.deb; clean python3 -B "$check" installed
fi
mkdir -m 700 "$cache"
make_args=(-C "$br" O="$out" BR2_EXTERNAL="$src/buildroot" BR2_DL_DIR="$work/dl" BR2_CCACHE_DIR="$work/ccache" BR2_PRIMARY_SITE= BR2_BACKUP_SITE= BANANA_ARMSX2_SOURCE_CACHE_DIR="$cache")
clean git clone --quiet --depth 1 --branch 2026.02.3 https://github.com/buildroot/buildroot.git "$br"
[[ $(clean git -C "$br" rev-parse HEAD) == 679b9ead7620bbf193620d1ebf56f53c1764d37a ]]
clean python3 -B "$src/tools/duolite/prepare-public-owner-clean-config.py" --out "$out"
clean make -s "${make_args[@]}" BR2_DEFCONFIG="$out/owner-clean.defconfig" defconfig
clean python3 -B "$src/tools/duolite/prepare-public-owner-clean-config.py" --verify "$out/.config"
clean python3 -B "$gate" prepare "$work"; clean make -s "${make_args[@]}" olddefconfig
minimum=$(sed -n 's/^BR2_HOST_CMAKE_AT_LEAST="\([^"]*\)"$/\1/p' "$out/.config")
[[ -n "$minimum" && $(clean "$br/support/dependencies/check-host-cmake.sh" "$minimum" /usr/bin/cmake) == /usr/bin/cmake ]]
clean make -s "${make_args[@]}" show-info > "$work/show-info.json"
clean python3 -B "$gate" graph "$work"
if [[ "$intent" == seven-sa-source-metadata ]]; then echo 'Metadata only. No source fetch, legal-info, compilation or install.'; exit 0; fi
(( $(df -Pk "$work" | awk 'NR==2{print $4}') >= 12*1024*1024 ))
clean python3 -B "$src/tools/duolite/armsx2-source/prepare-source.py" "$cache"
clean python3 -B "$gate" seed "$work"
clean make "${make_args[@]}" source
clean python3 -B "$gate" downloads "$work"
offline /bin/bash -ec 'test "$(id -u)" = "$1" && test "$(readlink /proc/self/ns/net)" != "$2" && test "$(grep -c : /proc/net/dev)" = 1 && grep -q "lo:" /proc/net/dev' _ "$uid" "$oldns"
set +e
offline make "${make_args[@]}" legal-info > "$work/legal-info.log" 2>&1; rc=$?
set -e
tail -n 30 "$work/legal-info.log"
clean python3 -B "$gate" legal "$work" "$rc"
if [[ "$intent" == seven-sa-legal-witness ]]; then echo 'Legal/source witness only. No compilation, install, artifact or rights approval.'; exit 0; fi
clean python3 -B "$gate" build-check "$work"
if ! offline make "${make_args[@]}" rootfs-squashfs > "$work/seven-build.log" 2>&1; then
    grep -Ei 'fatal error:|error:|Error [0-9]+|No space left on device|Killed|undefined reference|cannot find|ninja: build stopped' "$work/seven-build.log" | tail -n 40 | cut -c 1-2000 || true
    tail -n 100 "$work/seven-build.log" | cut -c 1-2000 || true; exit 1
fi
clean python3 -B "$src/tools/duolite/gpu-sa-integrated-sealed.py" "$work"
echo 'Seven-SA sealed owner-clean development root only; not bootable, launchable, OTA or release.'
