from pathlib import Path
import hashlib,shlex,subprocess as sp,json,sys
work=Path(sys.argv[1]).resolve()
out=next(Path.cwd().parent.glob("sm-full-sa-local-lock*/out"))
q=next(out.glob("build/banana-ppsspp-sa*/buildroot-build"))
orig=Path('/mnt/g/Duo-Front-raw-cache18/SM-PSP97')
lite=Path(__file__).resolve().parents[3]/'duo-sa/psp167'
def load(file,digest):
    if hashlib.sha256(file.read_bytes()).hexdigest()!=digest:raise ValueError(file)
    return file.read_text()
def swap(s,x,y):
    if s.count(x)!=1:raise ValueError(x)
    return s.replace(x,y)
s=load(orig/'SDLMain.cpp','672c83fa4fd0e899b0984896e70da42f4ef8af55f52524cb4dbab0c6eb70b415')
e=load(q.parent/'UI/EmuScreen.cpp','ad9326f3803634d4e0a778bb194efefac9e48e9d6303c8bd008a8a2416f4546e')
db=json.loads((q/'compile_commands.json').read_text())
def build(src,patched=False):
    (work/'SDLMain.cpp').write_text(src)
    link=shlex.split((q/'CMakeFiles/PPSSPPSDL.dir/link.txt').read_text())
    for name in ['SDL/SDLMain.cpp']+(['UI/EmuScreen.cpp'] if patched else []):
        cmd=next(x for x in db if x['file'].endswith('/'+name))
        args=shlex.split(cmd['command'])
        local=work/Path(name).name
        obj=local.with_suffix('.cpp.o')
        args[args.index('-o')+1]=str(obj)
        args[args.index('-c')+1]=str(local)
        args+=['-I'+str((q.parent/name).parent),'-I'+str(orig),f'-ffile-prefix-map={work}={orig}']
        if name.startswith('SDL/'):args+=['-DBANANA_OWNER_GPU_SA_PRIVATE_TEST=1']
        else:link.insert(1,str(obj))
        sp.run(args,cwd=cmd['directory'],check=True)
    for name in ['SDLMain','SDLJoystick','SDLGLGraphicsContext']:
        obj=name+'.cpp.o'
        link[link.index('CMakeFiles/PPSSPPSDL.dir/SDL/'+obj)]=str((work if name=='SDLMain' else orig)/obj)
    output=work/'PPSSPPSDL'
    link[link.index('-o')+1]=str(output)
    sp.run(link,cwd=q,check=True)
    sp.run([out/'host/bin/aarch64-linux-strip','--strip-unneeded',output],check=True)
    if (output.read_bytes()==(orig/output.name).read_bytes())==patched:raise ValueError('engine baseline')
    print('PASS',patched,hashlib.sha256(output.read_bytes()).hexdigest(),flush=True)
build(s)
s='#include <atomic>\nstd::atomic<bool> bananaFast167{false};\n'+s
s=s.replace('if (playing != last && send(control, playing ? "G" : "M", 1,','''const int state167=playing ? (bananaFast167.load() ? 2 : 1) : 0;
                if (state167 != last && send(control, state167==2 ? "F" : playing ? "G" : "M", 1,''')
if s.count("const int state167=")!=2:raise ValueError("state loops")
a=s.index('                    last = playing;',s.index('const int state167='))
b=s.index('            if (access((work + "/quit")',a)
old=s[a:b]
if s.count(old)!=2:raise ValueError("expected two control loops")
s=s.replace(old,'''                    last = state167;
                char request[3]{};
                auto length=recv(control,request,sizeof(request),MSG_DONTWAIT);
                if (playing && length==1 && request[0]=='P')
                    System_PostUIMessage(UIMessage::REQUEST_GAME_PAUSE);
                else if (playing && ((length==1 && request[0]=='T') ||
                         (length==2 && (request[0]=='S'||request[0]=='L') &&
                          request[1]>='1' && request[1]<='5')))
                    System_PostUIMessage(static_cast<UIMessage>(0x16701),request);
            }
''')
e='#include <atomic>\nextern std::atomic<bool> bananaFast167;\n'+e
anchor='void EmuScreen::sendMessage(UIMessage message, const char *value) {'
e=swap(e,anchor,anchor+'\n'+(lite/"dispatch.inc").read_text())
(work/'SDLMain.cpp').write_text(s)
(work/'EmuScreen.cpp').write_text(e)
e=swap(e,"void EmuScreen::update() {","void EmuScreen::update() {\n    bananaFast167.store(PSP_IsInited() && !bootPending_ && PSP_CoreParameter().fastForward);")
(work/"EmuScreen.cpp").write_text(e)
build(s,True)
