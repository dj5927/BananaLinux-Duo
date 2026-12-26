import shlex,subprocess,pathlib,concurrent.futures
p=pathlib.Path
commands=[shlex.split(s) for s in p('../clock46/original.log').read_text().splitlines() if s.startswith('/home/') and 'aarch64-linux-g++ ' in s and ' -o ' in s]
def out(c):return c[c.index('-o')+1]
def compile_one(c):
 assert c[0].endswith('/bin/aarch64-linux-g++') and not p(out(c)).is_absolute()
 print(c[-1],flush=True)
 subprocess.run(c,cwd='ui',check=True)
link,=[c for c in commands if out(c)=='banana-ui']
files=[c for c in commands if c[-1] in ('src/main.cpp','src/settings_gamepanel.cpp','src/settings.cpp','src/library.cpp','src/sound.cpp','src/carts.cpp')];assert len(files)==6
with concurrent.futures.ThreadPoolExecutor(2) as pool:list(pool.map(compile_one,files))
compile_one(link)
print('UI-PASS')
