"""Lite 140. Private top lease and optional shared frames. No second DRM owner."""
import hashlib,json,sys
from pathlib import Path

root=Path(sys.argv[1])
lib=root/"usr/libexec/banana"
etc=root/"etc/banana"
bin=root/"usr/bin"
def checked(path,pin):
    if path.is_symlink() or hashlib.sha256(path.read_bytes()).hexdigest()!=pin:
        raise ValueError(str(path))
    return path.read_bytes()
def edit(text,old,new):
    if text.count(old)!=1:raise ValueError(old)
    return text.replace(old,new)

for marker in ["duolite-fbneo-core-qualified.json","duolite-fbneo-dual-qualified","duolite-fbneo-portrait-lab"]:
    if (etc/marker).exists():raise ValueError(marker)
for file,src,old,new in [
    ("banana-ui","ui140/banana-ui","bd680dacdf5bd81bf9a81f7ca32947d753d1318ca21beea18219e3e22903e3bb","0410e4d4e2f0bdc496b9d35342df239a0690c3a00321bad02f75a7f8b00601f7"),
    ("bananafront","bf140/bananafront","dfcce1c9204cc6a28bf0eefe9adde70a895cec8d247b7f5c807c7a9943304841","bd117d9be86d23bd8db62022a322cec7f5c6bc37b147af279a083120df9d2a6f")]:
    checked(bin/file,old)
    (bin/file).write_bytes(checked(Path(src),new))
path=etc/"duolite-owner-bf-test.json"
manifest=json.loads(checked(path,"5ebd68bbb26400c860a2994b9e85c3995de88ff3e7db10b93731b0a360b404cd"))
manifest["frontend"]={"bytes":(bin/"bananafront").stat().st_size,"sha256":new}
old_scope=manifest["scope"]
manifest["scope"]=edit(old_scope,"single-top software test","single top lease with optional FBNeo lower frame transport test")
path.write_text(json.dumps(manifest,indent=2,sort_keys=True)+"\n")
path=lib/"bf-owner-test.py"
code=checked(path,"a95224003e56781c521a8fc0b85e75bec9eedb7c6aaccbf05259e088c8806452").decode()
path.write_text(edit(code,old_scope,manifest["scope"]))
path=lib/"ra-settings.py"
code=checked(path,"16ce428bc1eacb94fedeeb3a4397f6cd2ec90c3812d1a63a1a6a18a77d8d766a").decode()
key="            src=self.data.parent/'bananafront'"
path.write_text(edit(code,key,key+"""
            # Link the first FBNeo picture selection into the permanent store
            # even when the temporary integer-scaling profile was created first.
            if self.system=='fbneo' and owner_bf:
                src.mkdir(parents=True,exist_ok=True)
                (src/'fbneo-picture').mkdir(exist_ok=True)"""))
path=lib/"duolite-launch-hardware"
code=checked(path,"e736409dda645f2497d6901c1b3b8bb48d03542143bd4b7c50ce78b782690ece").decode()
path.write_text(code+"""
# An owner-only decision is final. A failed marker check must not be
# retried as a non-isolated route, even if a later Python process succeeds.
duo_nonprivate_core() {
    case "$1:$2" in
        fbneo:/usr/lib/libretro/fbneo_libretro.so|pcengine:/usr/lib/libretro/mednafen_pce_fast_libretro.so|pcenginecd:/usr/lib/libretro/mednafen_pce_fast_libretro.so) return 1 ;;
    esac
    duo_bf_core "$1" "$2"
}

# Only a sealed owner frame queue. Never grant a second display lease.
duo_portrait_lab() {
    [ "$BF_OWNER_TEST" = 1 ] && [ "${BANANA_SYSTEM:-}" = fbneo ] &&
    [ "$CORE" = /usr/lib/libretro/fbneo_libretro.so ] &&
    [ -n "${BANANA_FBNEO_DUAL_FD:-}" ] && [ -n "${BANANA_FBNEO_DUAL_GENERATION:-}" ] &&
    [ "${BANANA_FBNEO_DUAL_FD}" != "${BANANA_DRM_LEASE_FD:-}" ] &&
    [ "$(cat /etc/banana/duolite-fbneo-portrait-lab 2>/dev/null)" = duolite-fbneo-portrait-lab-v1 ]
}
""")
path=lib/"run-retroarch"
code=checked(path,"9d872d5dfe82ae79ae0f08a9f5bb9511fe9da51b1c4ef315aadc6685e1e5a4e5").decode()
a=code.index("    # Only exact qualified BF FBNeo")
b=code.index("    selected=",a)
code=code[:a]+code[b:]
anchor='    if duo_bf_owner_test_core "${BANANA_SYSTEM:-}" "$CORE"; then BF_OWNER_TEST=1; fi'
code=edit(code,anchor,anchor+"""
    if ! duo_portrait_lab || [ "$DUO_REQ" != 1 ]; then
        duo_fbneo_transport_clear
    fi""")
code=edit(code,'elif ! duo_bf_core ', 'elif [ "$BF_OWNER_TEST" != 1 ] && ! duo_nonprivate_core ')
path.write_text(code)
path=lib/"run-bananafront"
code=checked(path,"0bb2111c24e702a8aa15da37b3e45588275df52a5bf05b3393f9e93cf46ebcf7").decode()
code=edit(code,'duo_bf_core "${BANANA_SYSTEM:-}" "$CORE" && [ -p','[ -p')
code=edit(code,"        BF_OWNER_TEST=1\n        duo_fbneo_transport_clear","""        BF_OWNER_TEST=1
    elif ! duo_nonprivate_core "${BANANA_SYSTEM:-}" "$CORE"; then
        exit 69""")
a=code.index('    if [ "${BANANA_SYSTEM:-}" != fbneo')
b=code.index('        duo_fbneo_transport_clear',a)
code=code[:a]+'    if ! duo_portrait_lab; then\n'+code[b:]
code=edit(code,'SH=${BANANAFRONT_SHADER-$SH}    #','if [ "$BF_DUO" = 1 ] && duo_portrait_lab; then BANANAFRONT_SHADER=; fi\nSH=${BANANAFRONT_SHADER-$SH}    #')
path.write_text(code)
(etc/"duolite-fbneo-portrait-lab").write_text("duolite-fbneo-portrait-lab-v1\n")
