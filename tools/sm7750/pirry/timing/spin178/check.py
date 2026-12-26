from pathlib import Path
import hashlib, subprocess as sp, tempfile
here=Path(__file__).resolve().parent
p=Path('sat104/lite/vdp2.cpp')
assert p.read_bytes()==Path('sat104/sm/vdp2.cpp').read_bytes()
assert hashlib.sha256(p.read_bytes()).hexdigest()=='bd2184cafe56d168ff1b8e8b47a3c957220b71a009e6a5f96e8037a19e1afa6b'
s=p.read_text()
part=s[s.index('void VDP2SetFrameLimit('):s.index('void vdp2VBlankIN(void) {')]
assert part.count('sleeptime-1000')==2
fixture=(here.parent/'resume104/test.py').read_text().split("fixture = r'''")[1].split("'''")[0]
fixture=fixture.replace('return now++;','++polls;return now++;').replace('now+=us;', 'now+=us+late;').replace('u64 now;', 'u64 now,polls,late; int guard;')
source=fixture+part.replace('sleeptime-1000','sleeptime-guard')+(here/'matrix.inc').read_text()
with tempfile.TemporaryDirectory(dir='/dev/shm') as tmp:
    cpp=Path(tmp)/'matrix.cpp'
    exe=cpp.with_suffix('')
    cpp.write_text(source)
    results=[]
    for cc,run in [('g++',[]),(next(Path('..').glob('lite-734*/work/out/host/bin/aarch64-linux-g++')),['qemu-aarch64','-cpu','cortex-a53'])]:
        sp.run([cc,'-std=c++17','-O2','-static',cpp,'-o',exe],check=True)
        results.append(sp.check_output([*run,exe],timeout=30))
    assert results[0]==results[1]
    print(results[0].decode())
