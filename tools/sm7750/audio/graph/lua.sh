. ./env.sh
make -C lua-5.4.8/src -j3 liblua.a CC=aarch64-linux-gcc AR='aarch64-linux-ar rcu' RANLIB=aarch64-linux-ranlib MYCFLAGS='-O2 -fPIC -DLUA_USE_LINUX'
mkdir -p "$prefix/usr/lib/pkgconfig" "$prefix/usr/include/lua5.4"
cp lua-5.4.8/src/liblua.a "$prefix/usr/lib/"
cp lua-5.4.8/src/{lua,luaconf,lualib,lauxlib}.h "$prefix/usr/include/lua5.4/"
cat >"$prefix/usr/lib/pkgconfig/lua-5.4.pc" <<'PC'
Name: lua
Description: Lua for isolated ARM64 audio build
Version: 5.4.8
Libs: -llua -lm -ldl
PC
