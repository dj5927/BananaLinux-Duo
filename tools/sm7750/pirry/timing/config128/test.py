"""Probe Pirry's native Preference class with the packaged session output."""
import itertools
import os
from pathlib import Path
import runpy
import subprocess
import sys
import tempfile

root, probe = map(Path, sys.argv[1:])
folder = root/'usr/libexec/banana'
if probe.name == 'shared':
    folder /= 'sm7750/pirry'
sys.path.insert(0,str(folder))
adapter = runpy.run_path(str(folder/'saturn-supervisor.py'))
names = ('resolution','frameskip','compute','interlace','dsp')
base = ('3','off','on','off','off')
custom = ('2','on','off','on','on')
one = 'saturn/한글 폴더/게임 (1.1).chd'
other = 'saturn/다른 폴더/게임 (1.1).chd'


def write(path, prefix, values):
    path.write_text(''.join(f'{prefix}.{key} = {v}\n' for key,v in zip(names,values)))


def check(data, n, key, expected):
    run = data/str(n)
    run.mkdir()
    rom = data/'roms'/key
    game = adapter['game_key']('saturn', str(rom), key)
    env, args = adapter['prepare'](data,run,rom,game,True,profile_data=data)
    if '-nf' in args or args[-1] != str(rom):
        raise ValueError(args)
    wanted = (int(expected[0]), *(int(v=='on') for v in expected[1:]))
    result = subprocess.run(['qemu-aarch64','-L',root,probe,rom],env={
        'PATH':os.environ['PATH'],'HOME':env['HOME'],
        'BANANA_SATURN_CONFIG':env['BANANA_SATURN_CONFIG']},
        timeout=8,check=True,capture_output=True,text=True)
    got = tuple(map(int,result.stdout.strip().splitlines()[-1].split()))
    if got != wanted:
        raise ValueError((n,key,wanted,got))


with tempfile.TemporaryDirectory() as directory:
    data = Path(directory)
    settings = data/'banana'
    settings.mkdir()
    check(data,0,one,base)
    write(settings/'emulator-defaults.conf','saturn',custom)
    n = 1
    for row in itertools.product(('3','2','1'), *([('off','on')]*4)):
        write(settings/'rpg-per-game.conf',one.encode().hex(),row)
        check(data,n,one,row)
        check(data,n+1,other,custom)
        n += 2
    print('PASS',probe.name,n,'ARM64 Preference reads, native defaults, overrides and same-name titles')
