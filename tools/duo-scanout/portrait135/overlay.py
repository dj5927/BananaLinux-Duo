"""Build a private opt-in trial overlay in an empty scratch directory."""
import hashlib
from pathlib import Path
import subprocess
import sys

root,work=map(Path,sys.argv[1:])
lib='libSDL2-2.0.so.0'
sdl={'sat':'usr/lib/banana/owner-saturn-test/'+lib,'dc':'usr/lib/banana/owner-easycast-test/'+lib}
bin='usr/libexec/banana/'
sat=bin+'run-pirry-owner-test'
dc=bin+'run-owner-flycast'
sup=bin+'pirry-owner-test-supervisor.py'
old={
    sat:'d1c8716137111849a06127d2823cee2dc2913462253f52ccdf760f1c6a7609fb',
    dc:'2648fbfc56180689372cf9b308d3e95bba83f1663343876422434b6063ac36b8',
    sup:'ec3179bdedd1b6b3f7deeddf29b5bbbd1b6dd872bbd26a69e86e9c49cefd39c8',
    sdl['sat']:'854ff1f372791dc123809f2982006c804b244b4e034f022223ff75400c405741',
    sdl['dc']:'f2d566bafba1811fe88ae1430a150b5755a7f36d36957082df1c867d08a2941d'}
new={'sat':'b7167cf8d9d1a77226edd6073597f6c7f55686014ae1e4f61852c39e2af2b14d',
     'dc':'eb211ea70b61c5000a954f2ad8fc37f0b2e7f80d6b8021cab46db4bffcd5d21a'}

def digest(data):
    return hashlib.sha256(data).hexdigest()

def replace(s,a,b):
    if s.count(a)!=1:
        raise ValueError(a)
    return s.replace(a,b)

def guard(text,start,end,runtime,supervisor,expected):
    body=text[text.index(start):text.index(end,text.index(start))]
    script='set -eu\ndeny(){ exit 69; }\nruntime="$1"\nsupervisor="$2"\n'+body
    code=subprocess.run(['sh','-c',script,'guard',runtime,supervisor]).returncode
    if code!=expected:
        raise ValueError((start,code,expected))

out=work/'overlay'
if root.resolve()==Path('/') or out.exists():
    raise ValueError('expected offline inputs and new output')
for name,h in old.items():
    if (root/name).is_symlink() or digest((root/name).read_bytes())!=h:
        raise ValueError(name)
files={}
for key,name in sdl.items():
    files[name]=(work/key/'build/.libs'/lib).read_bytes()
    if digest(files[name])!=new[key]:
        raise ValueError(key)
marker='/data/banana/portrait135-test'
script=replace((root/sup).read_text(),old[sdl['sat']],new['sat'])
script=replace(script,'            env.update(SDL_VIDEODRIVER=',f'''            test_path=Path("{marker}")
            env["BANANA_PORTRAIT135"]="1" if test_path.is_file() and not test_path.is_symlink() else "0"
            env.update(SDL_VIDEODRIVER=''')
compile(script,sup,'exec')
files[sup]=script.encode()
launcher=replace((root/sat).read_text(),old[sdl['sat']],new['sat'])
files[sat]=replace(launcher,old[sup],digest(files[sup])).encode()
fly=replace((root/dc).read_text(),old[sdl['dc']],new['dc'])
files[dc]=replace(fly,'export BANANA_FLYCAST_OWNER_TEST=1',f'''export BANANA_PORTRAIT135=0
if [ -f {marker} ] && [ ! -L {marker} ]; then export BANANA_PORTRAIT135=1; fi
export BANANA_FLYCAST_OWNER_TEST=1''').encode()
for name,data in files.items():
    p=out/name
    p.parent.mkdir(parents=True,exist_ok=True)
    p.write_bytes(data)
    p.chmod((root/name).stat().st_mode & 0o777)
    print(digest(data),name)
for launcher,key,exe,end in ((sat,'sat','yabasanshiro','# Exactly'),(dc,'dc','flycast','unset LD_PRELOAD')):
    text=files[launcher].decode()
    subprocess.run(['sh','-n',out/launcher],check=True)
    trial=work/('checks-'+key)
    trial.mkdir()
    orig=(root/sdl[key]).parent
    for name in (exe,lib):
        source=(out/sdl[key]) if name==lib else orig/exe
        (trial/name).write_bytes(source.read_bytes())
        (trial/name).chmod(0o755)
    start='[ -x "$runtime/'+exe+'" ]'
    guard(text,start,end,trial,out/sup,0)
    guard(text,start,end,orig,out/sup,69)
    guard((root/launcher).read_text(),start,end,trial,out/sup,69)
for path,status in ((out/sup,0),(root/sup,69)):
    guard(files[sat].decode(),'[ -f "$supervisor" ]','exec /usr/bin/python3',work,path,status)
print('PASS candidate launch checks, mixed runtime and stale supervisor rejection')
