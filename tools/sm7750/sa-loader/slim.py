"""Compare offline unsigned AArch64 modules before/after GNU strip --strip-debug."""
from pathlib import Path
import hashlib
import struct
import subprocess
import sys


def require(ok, msg):
    if not ok:
        raise ValueError(msg)


def sections(path):
    data = path.read_bytes()
    require(not data.endswith(b'~Module signature appended~\n'), 'signed module')
    require(data[:6] == b'\x7fELF\x02\x01' and struct.unpack_from('<HH', data, 16) == (1, 183),
            'expected ELF64 LE AArch64 relocatable')
    start, = struct.unpack_from('<Q', data, 40)
    stride, count, index = struct.unpack_from('<HHH', data, 58)
    require(stride == 64 and 0 < index < count and start + count*64 == len(data),
            'unexpected section table or trailer')
    entries = [struct.unpack_from('<IIQQQQIIQQ', data, start + i*64) for i in range(count)]
    base, length = entries[index][4:6]
    strings = data[base:base+length]
    records = []
    for name, kind, flags, addr, pos, size, link, info, align, entsize in entries:
        label = strings[name:strings.index(0, name)]
        if flags & 2 or label.startswith(b'.BTF') or label == b'.modinfo':
            require(kind == 8 or pos+size <= len(data), 'section exceeds module')
            payload = b'' if kind == 8 else data[pos:pos+size]
            records.append((label, kind, flags, addr, size, align, entsize, hashlib.sha256(payload).digest()))
    require(any(r[0] == b'.modinfo' for r in records), 'module metadata missing')
    return sorted(records)


def relocs(objdump, path, records):
    raw = subprocess.check_output([objdump, '-r', *['-j'+r[0].decode() for r in records], str(path)], env={'LC_ALL':'C','PATH':'/usr/bin:/bin'})
    return [part for part in raw.split(b'RELOCATION RECORDS FOR ')[1:]
            if not part.startswith((b'[.debug', b'[.zdebug'))]


def main(source, dest, strip, objdump):
    require(source.is_dir() and not dest.exists() and not dest.is_symlink(), 'fresh destination required')
    files = sorted(source.rglob('*.ko'))
    require(files, 'no modules')
    dest.mkdir()
    before = after = 0
    for src in files:
        require(src.is_file() and not src.is_symlink(), 'expected regular module')
        out = dest/src.relative_to(source)
        out.parent.mkdir(parents=True, exist_ok=True)
        original = sections(src)
        subprocess.run([strip, '--strip-debug', '-o', out, src], check=True)
        require(original == sections(out), 'allocated section or BTF changed '+src.name)
        require(relocs(objdump, src, original) == relocs(objdump, out, original), 'relocations changed '+src.name)
        before += src.stat().st_size
        after += out.stat().st_size
    print('PASS', len(files), 'modules', before, '->', after)


if __name__ == '__main__':
    main(Path(sys.argv[1]), Path(sys.argv[2]), *sys.argv[3:])
