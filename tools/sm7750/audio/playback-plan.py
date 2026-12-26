"""Read-only SM7750 playback inventory. Never open or create sound devices."""
import argparse
import json
import os
from pathlib import Path
import re
import stat

PROFILES = {
    'retroid-duo': (b'Retroid Pocket Duo\0', b'retroidpocket,duo\0qcom,eliza\0'),
    'retroid-duo-lite-plus': (b'Retroid Pocket Duo Lite Plus\0',
                              b'retroidpocket,duo-lite-plus\0retroidpocket,duo\0qcom,eliza\0'),
}
MODEL = b'ELIZA-RetroidPocket-I2S\0'
COMPAT = b'qcom,eliza-sndcard\0qcom,sm8450-sndcard\0'


def require(ok, message):
    if not ok:
        raise ValueError(message)


def read_identity(node):
    return (node/'model').read_bytes(), (node/'compatible').read_bytes()


def discover(root, profile):
    dt = root/'sys/firmware/devicetree/base'
    require(profile in PROFILES and read_identity(dt) == PROFILES[profile], 'board mismatch')
    require(read_identity(dt/'sound') == (MODEL, COMPAT), 'unexpected sound binding')
    sound = root/'sys/class/sound'
    matches = []
    for card in sound.iterdir():
        match = re.fullmatch(r'card(0|[1-9][0-9]?)', card.name)
        if not match:
            continue
        node = card/'device/of_node'
        if node.exists() and node.samefile(dt/'sound'):
            matches.append((match[1], card.resolve(strict=True)))
    require(len(matches) == 1, 'need exactly one on-board ELIZA card')
    index, parent = matches[0]
    entries = {}
    for key, name in [('control', f'controlC{index}'), ('speaker', f'pcmC{index}D0p'),
                      ('headphones', f'pcmC{index}D1p')]:
        child = (sound/name).resolve(strict=True)
        require(child.parent == parent and child.name == name, 'wrong ALSA card relationship')
        raw = (child/'dev').read_bytes()
        require(re.fullmatch(rb'116:(0|[1-9][0-9]{0,6})\n', raw), 'invalid ALSA device number')
        minor = int(raw.split(b':')[1])
        require(minor < 1 << 20, 'minor out of range')
        entries[key] = (name, os.makedev(116, minor))
    require(len({dev for _, dev in entries.values()}) == 3, 'duplicate device number')
    return entries


def plan(root, profile, inspect=os.lstat):
    entries = discover(root, profile)
    def snapshot():
        directory = root/'dev/snd'
        parent = inspect(directory)
        require(stat.S_ISDIR(parent.st_mode), 'sound directory changed or symlinked')
        identities = [(parent.st_dev, parent.st_ino)]
        for name, dev in entries.values():
            info = inspect(directory/name)
            require(stat.S_ISCHR(info.st_mode) and info.st_rdev == dev, 'device differs from sysfs')
            identities.append((info.st_dev, info.st_ino))
        return identities

    initial = snapshot()
    require(entries == discover(root, profile), 'inventory changed')
    require(initial == snapshot(), 'device nodes replaced during discovery')
    return {key: dict(name=name, major=os.major(dev), minor=os.minor(dev))
            for key, (name, dev) in entries.items()}


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('profile', choices=PROFILES)
    args = parser.parse_args()
    print(json.dumps(plan(Path('/'), args.profile), sort_keys=True))
