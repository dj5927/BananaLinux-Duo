"""Offline SM7750 GLES PSP pair, never installed by this builder."""
from pathlib import Path
import hashlib, json, shlex, subprocess as sp, sys

out, donor, main = [Path(p).resolve() for p in sys.argv[1:]]
dest = Path.cwd()
src, = (out/'build').glob('banana-sdl3-3*')
psp, = (out/'build').glob('banana-ppsspp-sa*')
build = src/'buildroot-build'
q = psp/'buildroot-build'
cm = build/'CMakeFiles/SDL3-shared.dir'

def pinned(path, digest):
    data = path.read_bytes()
    if hashlib.sha256(data).hexdigest() != digest:
        raise ValueError(path)
    return data.decode()

def replace(s, key, value):
    if s.count(key) != 1:
        raise ValueError(key)
    return s.replace(key, value)

def finish(args, cwd, name):
    output = dest/(name+'.partial')
    args[args.index('-o')+1] = str(output)
    sp.run(args, cwd=cwd, check=True)
    sp.run([out/'host/bin/aarch64-linux-strip','--strip-unneeded',output],check=True)
    output.replace(dest/name)

video = src/'src/video/kmsdrm/SDL_kmsdrmvideo.c'
audio = src/'src/audio/alsa/SDL_alsa_audio.c'
pinned(video,'ad62a2b98ad694df3d140d6532d08490e13ef7cf830de2cd311f2ba90767025e')
a = pinned(audio,'34d0c891b8ac4f7829daba3acd4fee24cb5f1f3d7d3157b79681207d778fdd6c')
a = replace(a,'    ALSA_snd_pcm_start(device->hidden->pcm);',
            '    if (device->recording) ALSA_snd_pcm_start(device->hidden->pcm);')
v = pinned(donor/'SDL_kmsdrmvideo-owner-v2.c','6140b29e3ed66d235f6eed67c6d189a306110d944dc1b4bba03d54856aacf03e')
v = replace(v,'return SDL_getenv("BANANA_OWNER_GPU_SA_LEASE") != NULL;', 'return true;')
guard = """
    const char *board = getenv("BANANA_BOARD");
    const char *target = getenv("BANANA_SM7750_SA_TOP_LEASE");
    const char *upper = getenv("BANANA_TOP");
    const char *lower = getenv("BANANA_BOTTOM");
    const char *rotation = getenv("BANANA_TOP_ROTATION");
    if (!board || (strcmp(board,"retroid-duo") && strcmp(board,"retroid-duo-lite-plus")) ||
        !target || strcmp(target,board) || !upper || strcmp(upper,"DSI-1") ||
        !lower || strcmp(lower,"DSI-2") || !rotation || strcmp(rotation,"270") ||
        getenv("BANANA_PSP_LITE_OFFSCREEN")) return -1;
"""
v = replace(v,'    if (!opt ||',guard.replace('getenv','SDL_getenv').replace('strcmp','SDL_strcmp')+'    if (!opt ||')
v = replace(v,'duolite-gles-v1','sm7750-gles-v1')
v = replace(v,'    for (int i = 0; i < conn->count_modes; ++i) {',"""    {
        drmModeEncoder *enc = KMSDRM_drmModeGetEncoder(fd, conn->encoder_id);
        if (!enc) goto done;
        bool routed = enc->crtc_id == res->crtcs[0];
        KMSDRM_drmModeFreeEncoder(enc);
        if (!routed) goto done;
        drmModeCrtc *active = KMSDRM_drmModeGetCrtc(fd, res->crtcs[0]);
        if (!active) goto done;
        bool valid = active->mode_valid && active->mode.hdisplay == 1080 &&
                     active->mode.vdisplay == 1920;
        KMSDRM_drmModeFreeCrtc(active);
        if (!valid) goto done;
    }
    for (int i = 0; i < conn->count_modes; ++i) {""")
# Preserve the lease error and do not acquire input/VT after a failed display.
v = replace(v,'result = SDL_SetError("Could not open %s", viddata->devpath);','result = false;')
v = replace(v,'result = SDL_SetError("error getting KMSDRM displays information");','return false;')
v = replace(v,'    SDL_EVDEV_SetVTSwitchCallbacks(NULL, NULL, NULL, NULL);',
            '    if (viddata->video_init) SDL_EVDEV_SetVTSwitchCallbacks(NULL, NULL, NULL, NULL);')
v = replace(v,'    SDL_EVDEV_Quit();','    if (viddata->video_init) SDL_EVDEV_Quit();')
link = shlex.split((cm/'link.txt').read_text())
flags = [arg for row in (cm/'flags.make').read_text().splitlines()
         if row.startswith(('C_FLAGS =','C_DEFINES =','C_INCLUDES ='))
         for arg in shlex.split(row.split(' = ',1)[1])]
for unit, data in [(audio,a),(video,v)]:
    local = dest/unit.name
    local.write_text(data)
    obj = dest/(unit.name+'.o')
    sp.run([*link[:2],*flags,'-I'+str(unit.parent),'-c',local,'-o',obj],cwd=build,check=True)
    idx, = [i for i,arg in enumerate(link) if arg.endswith('/'+obj.name)]
    link[idx] = str(obj)
finish(link,build,'libSDL3.so.0')

pinned(psp/'SDL/SDLMain.cpp','3a7205e20207f47b38a824cdc8ef7c5acf739558fae274cd2cd25f225eb9a40f')
pinned(psp/'SDL/SDLGLGraphicsContext.cpp','6a3c9f37ae89d7e374dd514f61c0217e29d993cdd75ed33ea4768a7005b46446')
m = pinned(main,'53d213e1d021a6e6cfdf77cfc2df9b6d0c9857358b52db554ecdb63d8205d127')
gl = pinned(donor/'SDLGLGraphicsContext-owner-v4.cpp','d7095167b69c367c94a81afe237704d385d23717429f3720e6ed2908b03acd3c')
entry = 'int main(int argc, char *argv[]) {'
m = replace(m,entry,entry+guard.replace('return -1;', 'return 1;')+"""
    const char *driver = getenv("SDL_VIDEO_DRIVER");
    if (!driver || strcmp(driver,"kmsdrm") ||
        !lowerChannel(getenv("BANANA_SA_PAUSE_FILE"),getenv("BANANA_PSP_CONTROL")) ||
        !getenv("BANANA_OWNER_GPU_WORKDIR")) return 1;
""")
m = m.replace('duolite-gles-v1','sm7750-gles-v1').replace('Lite PSP','SM PSP')
m = replace(m,'liteVK=getenv("BANANA_PSP_LITE_OFFSCREEN") && !strcmp(getenv("BANANA_PSP_LITE_OFFSCREEN"),"1");','liteVK=false;')
start = m.index('if (!liteVK || backend != GPUBackend::VULKAN)')
m = m[:start]+'return false;'+m[m.index('\n',m.index('ctx=off;',start)):]
start = m.index('int swapped=LitePump(window);')
m = m[:start]+'int swapped=0;\n'+m[m.index('            std::string work',start):]
joy = pinned(psp/'SDL/SDLJoystick.cpp','0ab338afa095221dfd3065fc8b7d45d5e15e321a5da2eb8b89af543f0fa06641')
# The initial nonzero sample after attach was cached without being dispatched.
joy = replace(joy, '''if (iter == prevAxisValue_.end()) {
            prevAxisValue_[key] = value;
        } else if (iter->second != value) {'''.replace('    ', '\t'),
              'if (iter == prevAxisValue_.end() || iter->second != value) {')
joy = replace(joy, 'iter->second = value;', 'prevAxisValue_[key] = value;')
(dest/'lower-pad.h').write_bytes(Path(__file__).with_name('lower-pad.h').read_bytes())
(dest/'channel97.h').write_bytes(Path(__file__).with_name('channel97.h').read_bytes())
m = replace(m, 'static bool duoLowerMenu=false;', '''#include "lower-pad.h"
#include "channel97.h"
static LowerPad lowerPad;
static bool duoLowerMenu=false;''')
m = replace(m, '    if (duoLowerMenu && (event.type==SDL_EVENT_GAMEPAD_BUTTON_DOWN ||\n        event.type==SDL_EVENT_GAMEPAD_AXIS_MOTION || event.type==SDL_EVENT_KEY_DOWN))return;',
            '''    if (lowerPad.consume(event)) return;
    if (duoLowerMenu && event.type==SDL_EVENT_KEY_DOWN) return;''')
hook = '                    duoLowerMenu=requested;'
if m.count(hook)!=2 or 'joystick->registerEventHandler(' in m:
    raise ValueError('unexpected PSP input dispatch')
m = m.replace(hook,hook+'''
                    lowerPad.route(requested, [](const SDL_Event &e){
                        if (joystick) joystick->ProcessInput(e);
                    });''')
db = json.loads((q/'compile_commands.json').read_text())
link = shlex.split((q/'CMakeFiles/PPSSPPSDL.dir/link.txt').read_text())
for name, data in [('SDLMain.cpp',m),('SDLJoystick.cpp',joy),('SDLGLGraphicsContext.cpp',gl)]:
    local = dest/name
    local.write_text(data)
    obj = dest/(name+'.o')
    cc = next(x for x in db if x['file'].endswith('/SDL/'+name))
    args = shlex.split(cc['command'])
    args[args.index('-o')+1] = str(obj)
    args[args.index('-c')+1] = str(local)
    args += ['-DBANANA_OWNER_GPU_SA_PRIVATE_TEST=1','-I'+str(psp/'SDL')]
    sp.run(args,cwd=cc['directory'],check=True)
    link[link.index('CMakeFiles/PPSSPPSDL.dir/SDL/'+obj.name)] = str(obj)
finish(link,q,'PPSSPPSDL')
