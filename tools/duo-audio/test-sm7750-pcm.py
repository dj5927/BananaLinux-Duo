"""Trusted offline image only. ALSA file output, no mixer or physical device."""
import argparse
from importlib import import_module
import os
from pathlib import Path
import struct
import subprocess
import tempfile

inspect = import_module('check-sm7750').inspect


def pcm(root, conf, signal):
    env = dict(PATH=os.environ['PATH'], LC_ALL='C')
    return subprocess.check_output([
        'qemu-aarch64', '-cpu', 'cortex-a53', '-L', root,
        '-E', f'LD_LIBRARY_PATH={root}/usr/lib:{root}/lib',
        '-E', f'ALSA_CONFIG_PATH={conf}', root/'usr/bin/aplay',
        '-q', '-D', 'default', '-t', 'raw', '-f', 'S16_LE', '-r', '48000', '-c', '2'
    ], env=env, input=signal, timeout=20)


def test(args, tmp):
    root = args.root.resolve(strict=True)
    if root == Path('/'):
        raise ValueError('requires extracted root')
    # Left and right intentionally differ. Also exercise both signs,
    # extrema, silence, and exact one-LSB values on the first frame.
    values = [1, -1, -32768, 32767, 0, 0, 42, -77] * 3000
    raw = struct.pack('<24000h', *values)
    wide = struct.pack('<24000i', *(n << 16 for n in values))
    profile = args.hifi.read_text(encoding='utf-8-sig')
    swapped = tmp/'invalid.conf'
    swapped.write_text(profile.replace('"Speaker"', '"Headphones"', 1))
    for suffix, other in (('', '-lite-plus'), ('-lite-plus', '')):
        board = 'retroid-duo' + suffix
        dtb = args.dtbs / ('sm7750-retroidpocket-duo' + suffix + '.dtb')
        spec = inspect(board, dtb, root, args.hifi, args.dtc)
        for name, conf in [('retroid-duo'+other, args.hifi), (board, swapped)]:
            try:
                inspect(name, dtb, root, conf, args.dtc)
            except ValueError:
                continue
            raise RuntimeError('accepted incompatible board or route')
        for endpoint, index, fmt, expected in [
                ('speaker', 0, 'S32LE', wide), ('headphones', 1, 'S16LE', raw)]:
            if spec[endpoint] != dict(device=index, format=fmt):
                raise RuntimeError('endpoint mismatch')
            config = tmp/'playback.conf'
            config.write_text('pcm.!default { type plug slave { '
                              'pcm { type file slave.pcm { type null } '
                              'file "/dev/stdout" format "raw" } '
                              'format ' + fmt.replace('LE', '_LE') +
                              ' channels 2 rate 48000 } }\n')
            output = pcm(root, config, raw)
            # aplay may pad its final period with silence.
            if output[:len(expected)] != expected or any(output[len(expected):]):
                raise RuntimeError(f'changed samples on {board} {endpoint}')
            print(board, endpoint, 'PASS 12000 stereo frames incl. first frame')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ('root', 'dtbs', 'hifi'):
        parser.add_argument(key, type=Path)
    parser.add_argument('--dtc', default='dtc')
    with tempfile.TemporaryDirectory() as d:
        test(parser.parse_args(), Path(d))
