"""Read allowlisted BananaFront per-game choices for isolated Lite launchers."""
import configparser
import os
from pathlib import Path
import stat


def read(path):
    try:
        fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
    except FileNotFoundError:
        return ''
    with os.fdopen(fd, 'rb') as f:
        info = os.fstat(f.fileno())
        if not stat.S_ISREG(info.st_mode) or info.st_nlink != 1:
            raise ValueError('unsafe settings file')
        raw = f.read(2**21+1)
        if len(raw) > 2**21:
            raise ValueError('oversize settings')
        return raw.decode('utf-8-sig', 'replace')


def choices(data, key, system):
    if not key or any(c in key for c in '\0\r\n'):
        return {}
    prefix = key.encode('utf-8', 'surrogateescape').hex()+'.'
    result = {}
    valid = {'resolution': ('1', '2', '3'), 'frameskip': ('0', '1', '2'),
             'sound': ('on', 'off'), 'fps': ('on', 'off'), 'vsync': ('on', 'off')}
    if system == 'ps2':
        valid = {'ps2_resolution': ('1', '1.5', '2'), 'ee_cycle_rate': ('0', '-1', '-2'),
                 'ee_cycle_skip': ('0', '1'), 'turbo_speed': ('1.5', '2')}
    for path, start in [('emulator-defaults.conf', system+'.'), ('rpg-per-game.conf', prefix)]:
        for line in read(data/path).splitlines():
            name, sep, value = line.partition('=')
            if not sep or not name.strip().startswith(start):
                continue
            field = name.strip()[len(start):]
            if value.strip() in valid.get(field, ()):
                result[field] = value.strip()
            elif value.strip() == 'auto':
                result.pop(field, None)
    return result


def psp_config(home, work, values):
    """Use PPSSPP's absolute --config for one session. Never alter its original INI."""
    if not values:
        return []
    cfg = configparser.RawConfigParser(strict=False)
    cfg.optionxform = str
    src = home/'memstick/PSP/SYSTEM/ppsspp.ini'
    if src.parent.resolve() != src.parent:
        raise ValueError('noncanonical PSP system directory')
    cfg.read_string(read(src))
    for field, section, name in [('resolution','Graphics','InternalResolution'),
                                 ('frameskip','Graphics','FrameSkip'),
                                 ('vsync','Graphics','VerticalSync'),
                                 ('sound','Sound','Enable')]:
        if field not in values:
            continue
        if not cfg.has_section(section):
            cfg.add_section(section)
        v = values[field]
        cfg.set(section, name, {'on':'True', 'off':'False'}.get(v, v))
        if field == 'frameskip':
            cfg.set(section, 'AutoFrameSkip', 'False')
    target = work/'front-psp.ini'
    with target.open('x', encoding='utf-8') as f:
        cfg.write(f)
    return ['--config='+str(target)]


def flycast_config(values):
    fields = {'resolution': 'rend.Resolution', 'frameskip': 'ta.skip',
              'vsync': 'rend.vsync', 'fps': 'rend.ShowFPS'}
    opts = []
    for key, name in fields.items():
        if key not in values:
            continue
        value = values[key]
        if key == 'resolution':
            value = str(int(value)*480)
        if key in ('vsync', 'fps'):
            value = 'yes' if value == 'on' else 'no'
        opts.append('config:'+name+'='+value)
    return ','.join(opts)


if __name__ == '__main__':
    if Path('/etc/banana/board').read_text().strip() != 'duolite':
        raise SystemExit(1)
    print(flycast_config(choices(Path('/data/banana'), os.getenv('BANANA_GAME_KEY'), 'dreamcast')))
