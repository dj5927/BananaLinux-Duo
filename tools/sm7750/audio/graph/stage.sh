set -eu
base=stage/usr
out=$1/usr
test ! -e "$out"
mkdir -p "$out"/{bin,lib/{alsa-lib,pipewire-0.3,spa-0.2},share/{pipewire,licenses}}
cp "$base"/bin/{pipewire,pw-dump,wireplumber,wpctl} "$out/bin/"
cp -a "$base"/lib/{libpipewire-0.3.so.0*,libwireplumber-0.5.so.0*,wireplumber-0.5} "$out/lib/"
cp "$base/lib/alsa-lib/libasound_module_pcm_pipewire.so" "$out/lib/alsa-lib/"
for item in access adapter client-device client-node link-factory metadata protocol-native session-manager spa-node-factory rt;do
 cp "$base/lib/pipewire-0.3/libpipewire-module-$item.so" "$out/lib/pipewire-0.3/"
done
cp -a "$base"/lib/spa-0.2/{alsa,audioconvert,audiomixer,control,support,volume} "$out/lib/spa-0.2/"
cp -a "$base/share/wireplumber" "$out/share/"
cp "$base"/share/pipewire/{client.conf,client-rt.conf} "$out/share/pipewire/"
cp aligned/front-wp.conf "$out/share/wireplumber/wireplumber.conf.d/90-banana.conf"
cp pipewire-1.2.8/LICENSE "$out/share/licenses/pipewire-LICENSE"
cp pipewire-1.2.8/COPYING "$out/share/licenses/pipewire-COPYING"
cp wireplumber-0.5.10/LICENSE "$out/share/licenses/wireplumber-LICENSE"
cp lua-5.4.8/doc/readme.html "$out/share/licenses/lua-readme.html"
cp sources.sha256 "$out/share/licenses/"
