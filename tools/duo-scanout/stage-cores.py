"""Construct a fresh overlay from locally built Lite cores, never modify a live root."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import shutil
import subprocess


def digest(path):
    with path.open('rb') as f:
        return hashlib.file_digest(f, 'sha256').hexdigest()


def checked(ok, msg):
    if not ok:
        raise ValueError(msg)


def stage(build, reference, base, output, strip):
    specs = json.loads(Path(__file__).with_name('lite-cores.json').read_text())
    checked(base.resolve() != Path('/'), 'offline only')
    checked((base/'etc/banana/board').read_text().strip() == 'duolite', 'wrong board')
    checked((base/'etc/banana/update-family').read_text().strip() == 'duolite-rgds-v1', 'family')
    checked((base/'etc/banana/owner-local-test-only').is_file(), 'private Lite stage only')
    original = (base/'etc/banana/systems.conf').read_text()
    ref = reference.read_text(encoding='utf-8-sig')
    checked(hashlib.sha256(ref.encode()).hexdigest() == '533d5644df148a2db36326b6a8007acefa8dab6a5cb3bbb46208ca68e8497ca8',
            'requires pinned RG DS v0.8.0.41 systems.conf')
    sections = re.split(r'(?m)(?=^\[)', ref)
    blocks = []
    for system, spec in specs.items():
        pkg = spec['package'].removeprefix('libretro-')
        src = build/pkg
        name = spec['core']+'_libretro.so'
        checked(digest(build/(pkg+'.tar.gz')) == spec['sha256'], 'source archive '+pkg)
        checked(digest(src/spec['notice']) == spec['notice_sha256'], 'notice '+pkg)
        if pkg == 'fake08':
            checked(digest(build/'z8lua.tar.gz') == spec['submodule_sha256'], 'z8lua source')
            checked(digest(src/'libs/z8lua/lua.h') == spec['subnotice_sha256'], 'z8lua notice')
        path = src/'platform/libretro'/name if pkg == 'fake08' else src/name
        checked(not path.is_symlink() and path.is_file(), name)
        with path.open('rb') as f:
            header = f.read(20)
        checked(header[:6] == b'\x7fELF\x02\x01' and header[16:20] == b'\x03\0\xb7\0', 'not AArch64 '+name)
        checked(not (base/'usr/lib/libretro'/name).exists(), 'core already present '+name)
        mark = '['+system+']'
        checked(mark not in original.splitlines(), 'already configured '+system)
        block, = [s.strip() for s in sections if s.startswith(mark+'\n')]
        commands = [l.strip() for l in block.splitlines() if l.partition('=')[0].strip() == 'run']
        if system == 'pico-8':
            official = 'run = /usr/libexec/banana/run-pico8 %ROM%'
            checked(commands == [official], system)
            # The vendor executable needs a separate Lite display integration.
            block = block.replace(official, 'run = /usr/libexec/banana/run-retroarch fake08 %ROM%')
        else:
            checked(commands == ['run = /usr/libexec/banana/run-retroarch '+spec['core']+' %ROM%'], system)
        blocks.append(block)
    output.mkdir()
    cores = output/'usr/lib/libretro'
    cores.mkdir(parents=True)
    for spec in specs.values():
        src = build/spec['package'].removeprefix('libretro-')
        name = spec['core']+'_libretro.so'
        binary = src/'platform/libretro'/name if spec['core'] == 'fake08' else src/name
        subprocess.run([strip, '--strip-unneeded', '-o', cores/name, binary], check=True)
        (cores/name).chmod(0o644)
        dest = output/'usr/share/licenses'/spec['package']
        dest.mkdir(parents=True)
        shutil.copyfile(src/spec['notice'], dest/spec['notice'])
        if spec['core'] == 'fake08':
            shutil.copyfile(src/'libs/z8lua/lua.h', dest/'z8lua-notice.h')
    msx = build/'bluemsx/system/bluemsx'
    for part in ('Databases', 'Machines/MSX - C-BIOS', 'Machines/MSX2 - C-BIOS', 'Machines/MSX2+ - C-BIOS'):
        source = msx/part
        checked(not source.is_symlink() and not any(p.is_symlink() for p in source.rglob('*')), part)
        shutil.copytree(source, output/'usr/share/libretro/bluemsx'/part)
    for path in (output/'usr/share/libretro/bluemsx').rglob('*'):
        path.chmod(0o755 if path.is_dir() else 0o644)
    cfg = output/'etc/banana/systems.conf'
    cfg.parent.mkdir(parents=True)
    cfg.write_text(original.rstrip()+'\n\n'+'\n\n'.join(blocks)+'\n')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ('build', 'reference', 'base', 'output', 'strip'):
        parser.add_argument(key, type=Path)
    stage(**vars(parser.parse_args()))
