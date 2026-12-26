unsquashfs -cat /mnt/g/Duo-Front-raw-cache18/root-Route170.squashfs usr/bin/banana-ui | cmp - banana-ui
python3 -B "$guest176/apply.py" src
rm obj/main.o
python3 -B build.py "$PWD/obj"
if cmp -s banana-ui "$out/banana-ui";then exit 1;fi
out=/mnt/g/Duo-Front-raw-cache18/guest176
mkdir -p "$out"
if [[ -f $out/banana-ui ]];then cmp banana-ui "$out/banana-ui";else cp banana-ui "$out/";fi
sha256sum "$out/banana-ui"
echo PASS176
