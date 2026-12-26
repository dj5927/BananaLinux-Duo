python3 -B "$patch169/apply.py" "$work/lite/src" lite
sed -i "s/(main,'carts')/(main,'carts'),(main,'settings')/" "$work/lite/build.py"
rm "$work/lite/obj/"{main,settings_gamepanel}.o
(cd "$work/lite";python3 -B build.py "$PWD/obj")
if [[ -f "$dest/lite" ]];then
    cmp "$work/lite/banana-ui" "$dest/lite"
else
    cp "$work/lite/banana-ui" "$dest/lite"
fi
