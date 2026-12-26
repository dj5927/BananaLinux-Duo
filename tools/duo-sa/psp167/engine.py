from pathlib import Path
import hashlib,shlex,subprocess as sp,json,sys
base=Path.cwd()
out=next(base.parent.glob('lite-7343*/work/out'))
q=next(out.glob("build/banana-ppsspp-sa*/buildroot-build"))
work=Path(sys.argv[1])
orig=base/'p12d/psp'
def load(file,digest):
    if hashlib.sha256(file.read_bytes()).hexdigest()!=digest:raise ValueError(file)
    return file.read_text()
def swap(s,x,y):
    if s.count(x)!=1:raise ValueError(x)
    return s.replace(x,y)
s=load(orig/'SDLMain.cpp','f1ef838cc763203958d4b454c13573a4f1142e2e86130102606ed62b10e468aa')
e=load(q.parent/'UI/EmuScreen.cpp','ad9326f3803634d4e0a778bb194efefac9e48e9d6303c8bd008a8a2416f4546e')
compiler=load(orig/'compile.py','35c24ce47ec1361120b3f13e58e45cf68160e68eb0b629c1c7773795302bca64')
compiler=swap(compiler,'builds=work.parents[2]',f'builds=Path({str(base.parent)!r})')
compiler=swap(compiler,"sp.run(args,cwd=q,check=True)",f"args.append('-ffile-prefix-map={work}={base}/p12c/psp')\nsp.run(args,cwd=q,check=True)")
def run(source):
    (work/'compile.py').write_text(source)
    sp.run([sys.executable,'-B','compile.py'],cwd=work,check=True)
(work/'SDLMain.cpp').write_text(s)
run(compiler)
if (work/'PPSSPPSDL').read_bytes()!=(orig/'PPSSPPSDL').read_bytes():raise ValueError('baseline')
print('PASS exact 166 engine',flush=True)
s='#include <atomic>\nstd::atomic<bool> bananaFast167{false};\n'+s
s=swap(s,'if (playing != last && send(control, playing ? "G" : "M", 1,','''const int state167=playing ? (bananaFast167.load() ? 2 : 1) : 0;
                if (state167 != last && send(control, state167==2 ? "F" : playing ? "G" : "M", 1,''')
a=s.index('                    last = playing;',s.index('const int state167='))
b=s.index('            if (access((work + "/quit")',a)
s=s[:a]+'''                    last = state167;
                char request[3]{};
                auto length=recv(control,request,sizeof(request),MSG_DONTWAIT);
                if (playing && length==1 && request[0]=='P')
                    System_PostUIMessage(UIMessage::REQUEST_GAME_PAUSE);
                else if (playing && ((length==1 && request[0]=='T') ||
                         (length==2 && (request[0]=='S'||request[0]=='L') &&
                          request[1]>='1' && request[1]<='5')))
                    System_PostUIMessage(static_cast<UIMessage>(0x16701),request);
            }
'''+s[b:]
e='#include <atomic>\nextern std::atomic<bool> bananaFast167;\n'+e
anchor='void EmuScreen::sendMessage(UIMessage message, const char *value) {'
e=swap(e,anchor,anchor+'\n'+Path(__file__).with_name('dispatch.inc').read_text())
(work/'SDLMain.cpp').write_text(s)
(work/'EmuScreen.cpp').write_text(e)
e=swap(e,"void EmuScreen::update() {","void EmuScreen::update() {\n    bananaFast167.store(PSP_IsInited() && !bootPending_ && PSP_CoreParameter().fastForward);")
(work/"EmuScreen.cpp").write_text(e)
db=json.loads((q/'compile_commands.json').read_text())
cmd=next(x for x in db if x['file'].endswith('/UI/EmuScreen.cpp'))
args=shlex.split(cmd['command'])
args[args.index('-o')+1]=str(work/'EmuScreen.o')
args[args.index('-c')+1]=str(work/'EmuScreen.cpp')
args+=['-I'+str(q.parent/'UI')]
sp.run(args,cwd=cmd['directory'],check=True)
run(swap(compiler,'sp.run(link,cwd=q,check=True)',"link.insert(1,str(work/'EmuScreen.o'))\nsp.run(link,cwd=q,check=True)"))
