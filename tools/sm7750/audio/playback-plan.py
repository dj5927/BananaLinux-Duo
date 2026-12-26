"""Read-only SM7750 playback inventory. Never open or create sound devices."""
import argparse
from contextlib import contextmanager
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


@contextmanager
def playback_node(root, profile, route):
    """Hold one playback node by O_PATH for the trusted audio service.

    O_PATH cannot stream samples. Revalidate a subsequently opened PCM
    before using it. Do not pass the sound directory or mixer to clients.
    """
    require(route in ('speaker', 'headphones'), 'not a playback route')
    with _endpoint(root, profile, route) as pair:
        yield pair


@contextmanager
def jack_reader(root, profile, control_fd, read):
    """Borrow the service's read-only control descriptor. Never forward it."""
    import fcntl
    with _endpoint(root, profile, 'control') as (_, validate):
        def sample():
            validate(control_fd)
            flags = fcntl.fcntl(control_fd, fcntl.F_GETFL)
            require(not flags & os.O_PATH and flags & os.O_ACCMODE == os.O_RDONLY,
                    'need a read-only control descriptor')
            value = read(control_fd)
            validate(control_fd)
            require(type(value) is int and value in (0, 1), 'unknown headphone jack state')
            return 'headphones' if value else 'speaker'
        yield sample


@contextmanager
def _endpoint(root, profile, route):
    inventory = discover(root, profile)
    name, expected = inventory[route]
    directory = root/'dev/snd'
    flags = os.O_PATH | os.O_CLOEXEC | os.O_NOFOLLOW
    parent = os.open(directory, flags | os.O_DIRECTORY)
    try:
        node = os.open(name, flags, dir_fd=parent)
        try:
            def check(fd):
                info = os.fstat(fd)
                require(stat.S_ISCHR(info.st_mode) and info.st_rdev == expected,
                        'wrong playback endpoint')
                require(os.path.samestat(os.fstat(node), info), 'different opened PCM')
                require(os.path.samestat(os.fstat(parent), os.lstat(directory)),
                        'sound directory replaced')
                require(os.path.samestat(info, os.lstat(directory/name)),
                        'playback node replaced')
                require(discover(root, profile) == inventory, 'ALSA card changed')
            check(node)
            yield node, check
        finally:
            os.close(node)
    finally:
        os.close(parent)


@contextmanager
def playback_config(root, profile, route):
    """Pin a single playback node and emit an isolated server-only ALSA config."""
    with playback_node(root, profile, route) as (pinned, check):
        name, number = discover(root, profile)[route]
        match = re.fullmatch(r'pcmC(0|[1-9][0-9]?)D([01])p', name)
        require(match and os.fstat(pinned).st_rdev == number, 'changed PCM identity')
        card, device = map(int, match.groups())
        require(device == {'speaker': 0, 'headphones': 1}[route], 'incorrect route')
        config = f'pcm.!default {{ type hw card {card} device {device} }}\n'
        check(pinned)
        yield config, pinned, check


def diagnose(root, profile, inspect=os.lstat):
    """Classify registration separately from visibility in the caller's /dev."""
    try:
        expected = discover(root, profile)
    except (OSError, ValueError) as error:
        return dict(stage='registration', reason=str(error))
    try:
        plan(root, profile, inspect)
        require(discover(root, profile) == expected, 'inventory changed')
    except (OSError, ValueError) as error:
        try:
            require(discover(root, profile) == expected, 'inventory changed')
        except (OSError, ValueError) as change:
            return dict(stage='registration', reason=str(change))
        return dict(stage='visibility', reason=str(error))
    return dict(stage='nodes-matched')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('profile', choices=PROFILES)
    parser.add_argument('--diagnose', action='store_true', help='report registration or visibility failures')
    args = parser.parse_args()
    if args.diagnose:
        result = diagnose(Path('/'), args.profile)
        print(json.dumps(result, sort_keys=True))
        raise SystemExit(0 if result['stage'] == 'nodes-matched' else 1)
    print(json.dumps(plan(Path('/'), args.profile), sort_keys=True))
