"""Offline ARMADA route preflight. No mixer, device or filesystem writes."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import subprocess

PANELS = {
    'retroid-duo': ('vtdr6130,rpduo', 'retroidpocket,rpduo-panel-bottom'),
    'retroid-duo-lite-plus': ('retroidpocket,duolite-plus-hx83112a',
                              'retroidpocket,duolite-plus-gh7005'),
}


def inspect(board, dtb, root, hifi, dtc):
    dts = subprocess.check_output([dtc, '-q', '-I', 'dtb', '-O', 'dts', dtb],
                                  text=True)
    match = re.search(r'^\tcompatible = (.*);$', dts, re.M)
    expected = ['retroidpocket,duo', 'qcom,eliza']
    if board == 'retroid-duo-lite-plus':
        expected.insert(0, 'retroidpocket,duo-lite-plus')
    if not match or re.findall(r'"([^"]+)"', match[1]) != expected:
        raise ValueError('ordered board identity mismatch')
    label = 'Retroid Pocket Duo' if board == 'retroid-duo' else 'Retroid Pocket Duo Lite Plus'
    if re.findall(r'^\tmodel = "([^"]+)";$', dts, re.M) != [label]:
        raise ValueError('board name mismatch')
    for name in (*PANELS[board], 'qcom,eliza-sndcard'):
        if dts.count('compatible = "' + name + '"') != 1:
            raise ValueError(name)
    if dts.count('compatible = "awinic,aw88166"') != 2 or (
            'model = "ELIZA-RetroidPocket-I2S";' not in dts):
        raise ValueError('unexpected sound card or amplifier count')
    view = root / 'usr/share/banana/sm7750/shared-firmware-views' / board
    for rel in ('qcom/eliza/ELIZA-RetroidPocket-I2S-tplg.bin',
                'qcom/sm7750/retroidpocket/duo/aw883xx_acf.bin'):
        path = view / rel
        if not path.is_file() or not path.stat().st_size:
            raise ValueError(rel)
    conf = hifi.read_text(encoding='utf-8-sig')
    # Keep labels, mixer sequences and jack controls tied to the reviewed
    # reference, even if the four numeric PCM indices have not changed.
    if hashlib.sha256(conf.encode()).hexdigest() != (
            '4fa976a0dfa27870e7e81db181cf2ca0b1558d7235a6bbc5401e83c5dcdf2b61'):
        raise ValueError('unreviewed ELIZA HiFi profile')
    for key, devices in [('Playback', ['0', '1']), ('Capture', ['2', '3'])]:
        if re.findall(r'^\s*' + key + r'PCM\s+"hw:\$\{CardId\},(\d+)"', conf,
                      re.M) != devices:
            raise ValueError(key + ' PCM mismatch')
    return dict(board=board, panels=PANELS[board], rate=48000, channels=2,
                speaker=dict(device=0, format='S32LE'),
                headphones=dict(device=1, format='S16LE'),
                capture=[2, 3], activation_permitted=False)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('board', choices=PANELS)
    for arg in ('dtb', 'root', 'hifi'):
        parser.add_argument(arg, type=Path)
    parser.add_argument('--dtc', default='dtc')
    print(json.dumps(inspect(**vars(parser.parse_args())), indent=2))
