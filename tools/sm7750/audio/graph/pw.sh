. ./env.sh
meson setup pw pipewire-1.2.8 --cross-file "$H/etc/meson/cross-compilation.conf" --prefix /usr --libdir lib --buildtype release --strip -Dauto_features=disabled -Dspa-plugins=enabled -Dalsa=enabled -Dpipewire-alsa=enabled -Daudiomixer=enabled -Daudioconvert=enabled -Dsupport=enabled -Dvolume=enabled -Dcontrol=enabled -Dsession-managers=[] -Dlegacy-rtkit=false -Dudev=enabled
ninja -C pw -j3
DESTDIR="$prefix" ninja -C pw install
