"""Build one pinned core using a Lite Buildroot host toolchain and local archives."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import tarfile


def unpack(path, checksum, dest):
    with path.open('rb') as stream:
        if hashlib.file_digest(stream, 'sha256').hexdigest() != checksum:
            raise ValueError('unexpected archive ' + str(path))
        stream.seek(0)
        with tarfile.open(fileobj=stream, mode='r:gz') as tar:
            members = tar.getmembers()
            top, = {m.name.split('/')[0] for m in members}
            if not top or top in ('.', '..'):
                raise ValueError('invalid archive root')
            for member in members:
                if member.name == top:
                    continue
                member.name = member.name.partition('/')[2]
                tar.extract(member, dest, filter='data')


def build(spec, host, work):
    name = spec['package'].removeprefix('libretro-')
    src = work/name
    src.mkdir()
    unpack(work/(name+'.tar.gz'), spec['sha256'], src)
    cwd = src
    if name == 'fake08':
        unpack(work/'z8lua.tar.gz', spec['submodule_sha256'], src/'libs/z8lua')
        cwd = src/'platform/libretro'
    options = {
        'vice': ['EMUTYPE=x64sc'],
        'dosbox-pure': ['MAKE_CPUFLAGS=-DPAGESIZE=4096 -mcpu=cortex-a73'],
        'mupen64plus-next': ['ARCH=aarch64', 'WITH_DYNAREC=aarch64', 'FORCE_GLES3=1',
                             'HAVE_PARALLEL_RSP=0'],
    }
    tools = [('CC', 'gcc'), ('CXX', 'g++'), ('AS', 'as'), ('AR', 'ar'), ('STRIP', 'strip')]
    args = [key+'='+str(host/'bin'/('aarch64-linux-'+tool)) for key, tool in tools]
    subprocess.run(['make', '-j4', 'platform=unix', *args, *options.get(name, [])],
                   cwd=cwd, check=True)
    if not (cwd/(spec['core']+'_libretro.so')).is_file():
        raise ValueError('output missing')


if __name__ == '__main__':
    specs = json.loads(Path(__file__).with_name('lite-cores.json').read_text())
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('system', choices=specs)
    parser.add_argument('host', type=Path)
    parser.add_argument('work', type=Path)
    a = parser.parse_args()
    build(specs[a.system], a.host.resolve(), a.work.resolve())
