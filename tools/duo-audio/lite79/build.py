from pathlib import Path
import subprocess as sp,sys,hashlib,shlex,tempfile
src,kms,stock,dest=map(lambda s:Path(s).resolve(),sys.argv[1:])
build=src/'buildroot-build'
cm=build/'CMakeFiles/SDL3-shared.dir'
unit=src/'src/audio/alsa/SDL_alsa_audio.c'
def digest(p):return hashlib.sha256(p.read_bytes()).hexdigest()
if hashlib.sha256(unit.read_bytes()).hexdigest()!='34d0c891b8ac4f7829daba3acd4fee24cb5f1f3d7d3157b79681207d778fdd6c':
    raise ValueError("unknown SDL3 source")
s=unit.read_text()
key='    ALSA_snd_pcm_start(device->hidden->pcm);'
if s.count(key)!=1 or 'ctx->swparams, 1);' not in s:raise ValueError('unexpected playback initialization')
s=s.replace(key,'    if (device->recording) ALSA_snd_pcm_start(device->hidden->pcm);')
dest.mkdir()
with tempfile.TemporaryDirectory() as td:
    tmp=Path(td)
    local=tmp/unit.name
    local.write_text(s)
    link=shlex.split((cm/'link.txt').read_text())
    def index(name):
        i,=[i for i,arg in enumerate(link) if arg.endswith('/'+name+'.c.o')]
        return i
    link[index('SDL_kmsdrmvideo')]=str(kms)
    link[link.index('-o')+1]=str(tmp/'out.so')
    def relink(out):
        sp.run(link,cwd=build,check=True)
        sp.run([link[0].removesuffix('gcc')+'strip','-o',out,tmp/'out.so'],check=True)
        print(out.name,digest(out))
    relink(tmp/'control')
    if digest(tmp/'control')!=digest(stock):raise ValueError('owner baseline differs')
    flags=[arg for row in (cm/'flags.make').read_text().splitlines() if row.startswith(('C_FLAGS =','C_DEFINES =','C_INCLUDES =')) for arg in shlex.split(row.split(' = ',1)[1])]
    obj=tmp/'alsa.o'
    sp.run([*link[:2],*flags,'-I'+str(unit.parent),'-c',local,'-o',obj],cwd=build,check=True)
    link[index('SDL_alsa_audio')]=str(obj)
    relink(dest/'libSDL3.so.0')
