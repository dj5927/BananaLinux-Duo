from pathlib import Path
import hashlib
import subprocess


def bind_publisher(link, archive, mapfile):
    archive = archive.resolve(strict=True)
    if hashlib.sha256(archive.read_bytes()).hexdigest() != '0ac4ec5ed8a953d7fc0f7d3f31db98c1bc7ef5ecd035e1b805b31971818864fc':
        raise ValueError('unreviewed private ARMSX2 archive')
    obj = subprocess.check_output(['ar', 'p', archive, 'GSHeadlessPresent.cpp.o'])
    if hashlib.sha256(obj).hexdigest() != '5ee1c9080ee18f3a3d7b0dcf03cb394fa367cb2c4f4362bd332f07a6139c93c1':
        raise ValueError('unexpected publisher object')
    targets = [i for i, item in enumerate(link) if Path(item).name == 'libpcsx2.a']
    if not targets or any(link[i] != '../pcsx2/libpcsx2.a' for i in targets):
        raise ValueError('unrecognized engine link')
    for i in targets:
        link[i] = str(archive)
    link.append('-Wl,-Map=' + str(mapfile.resolve()))
    print('Replaced engine archive occurrences', len(targets))


def check_engine(executable):
    data = executable.read_bytes()
    for marker in (b'BANANA_OWNER_ARMSX2_FRAME_FD', b'Owner ARMSX2 perf window=',
                   b'BANANA_LITE_FIXED_TEMPO', b'BANANA_OWNER_ARMSX2_PROFILE_V1'):
        if marker not in data:
            raise ValueError('missing engine component ' + marker.decode())


def check_map(mapfile, archive):
    evidence = [line for line in mapfile.read_text().splitlines()
                if 'libpcsx2.a(GSHeadlessPresent.cpp.o)' in line and '.text' in line]
    if not evidence or not all(str(archive.resolve()) in line for line in evidence):
        raise ValueError('missing or mixed publisher object in linker map')
    print('PASS async publisher text from reviewed archive')
