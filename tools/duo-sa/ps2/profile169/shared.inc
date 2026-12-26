unsquashfs -cat sm168/A.sqfs usr/bin/banana-ui | cmp - "$work/shared/ui/banana-ui"
python3 -B "$patch169/apply.py" "$src" shared
sed -i 's|"src/sound.cpp")|"src/sound.cpp","src/settings.cpp")|' "$work/shared/build.py"
(cd "$work/shared";python3 -B build.py)
if [[ -f "$dest/shared" ]];then
    cmp "$work/shared/ui/banana-ui" "$dest/shared"
else
    cp "$work/shared/ui/banana-ui" "$dest/shared"
fi
