. ./env.sh
lib="$prefix/usr/lib"
inc="$prefix/usr/include"
test -e "$lib/libpipewire-0.3.so"
sed -e "s|^pkg_config_libdir = '|pkg_config_libdir = '$lib/pkgconfig:|" \
 -e "s|^c_args = \\[|c_args = ['-I$inc/pipewire-0.3', '-I$inc/spa-0.2', '-I$inc/lua5.4', |" \
 -e "s|^c_link_args = .*|c_link_args = ['-L$lib', '-Wl,-rpath-link,$lib']|" "$H/etc/meson/cross-compilation.conf" >cross.ini
meson setup wp wireplumber-0.5.10 --cross-file cross.ini --prefix /usr --libdir lib --buildtype release --strip -Dauto_features=disabled -Dtests=false -Ddbus-tests=false -Dsystem-lua=true -Dsystemd-system-service=false -Dsystemd-user-service=false
ninja -C wp -j3
DESTDIR="$prefix" ninja -C wp install
