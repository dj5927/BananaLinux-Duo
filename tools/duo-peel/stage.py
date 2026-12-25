"""Stage the locally built Alpha 04 ZIP into a new offline package directory only."""
import argparse
import hashlib
import json
from pathlib import Path
import stat
from zipfile import ZipFile

PREFIX = 'store/apps/peel-duolite/'
BIN = {'library','runtime/peel','runtime/peel-cia'}
CORES = {'runtime/azahar_libretro.so','runtime/azahar_vulkan_libretro.so'}


def check(value, why):
    if not value:
        raise ValueError(why)


def verify(root):
    meta = json.loads((root/'runtime/peel-runtime.json').read_bytes())
    check(meta['release']=='v0.3.1-duolite.4' and meta['board']=='duolite'
          and meta['system_mesa'] is True and meta['update_channel'] is None, 'package profile')
    check((root/'VERSION').read_bytes()==b'0.3.1-duolite.4\n' and
          (root/'runtime/duolite').read_bytes()==b'duolite\n', 'board markers')
    hashes = meta['sha256']
    files = set()
    for path in root.rglob('*'):
        check(not path.is_symlink(), path)
        if path.is_dir():
            continue
        name = path.relative_to(root).as_posix()
        check(path.is_file() and not path.stat().st_mode & 0o022, name)
        if name=='runtime/peel-runtime.json':
            continue
        files.add(name)
        data = path.read_bytes()
        check(hashlib.sha256(data).hexdigest()==hashes.get(name), name)
        if name in BIN | CORES:
            check(data[:6]==b'\x7fELF\x02\x01' and data[18:20]==b'\xb7\x00', name)
        if name in BIN:
            check(path.stat().st_mode & 0o111, name)
        check('libMali' not in name and not name.startswith('runtime/mesa/'), name)
    check(files == set(hashes) and BIN | CORES | {'run-peel','play.sh','runtime/core-options.cfg',
          'runtime/licenses/Peel.txt','runtime/licenses/Dynarmic-LICENSE.txt'} <= files, 'inventory')
    check(len({hashes[x] for x in CORES}) == 2, 'identical cores')
    print('PASS Lite Alpha 04 package:',len(files),'members')


def stage(archive, target):
    target.mkdir()
    with ZipFile(archive) as z:
        for entry in z.infolist():
            if not entry.filename.startswith(PREFIX):
                continue
            name = entry.filename[len(PREFIX):]
            check(not set(name.split('/')) & {'','.','..'} and '\\' not in name and
                  stat.S_ISREG(entry.external_attr >> 16), name)
            path = target/name
            path.parent.mkdir(parents=True, exist_ok=True)
            with path.open('xb') as stream:
                stream.write(z.read(entry))
            path.chmod(0o755 if name in BIN | {'run-peel','play.sh'} else 0o644)
    verify(target)


if __name__ == '__main__':
    p = argparse.ArgumentParser()
    p.add_argument('directory',type=Path)
    p.add_argument('--local-build',type=Path)
    args = p.parse_args()
    if args.local_build:
        stage(args.local_build,args.directory)
    else:
        verify(args.directory)
