"""Confirm the private Lite ARM64 frontend really links the Vulkan publisher."""
from pathlib import Path
import re
import subprocess
import sys
from linkfix import check_engine, check_map

binary, archive, mapfile, objdump = map(Path, sys.argv[1:])
check_map(mapfile, archive)
check_engine(binary)
lines = mapfile.read_text().splitlines()


def code(symbol):
    row, = [s.split() for s in lines if s.rstrip().endswith(' ' + symbol)]
    start, size = int(row[0], 16), int(row[2], 16)
    if not 0 < size < 65536:
        raise ValueError('unexpected symbol size')
    data = subprocess.check_output([objdump, '-d', '--start-address='+hex(start),
                                    '--stop-address='+hex(start+size), binary], text=True)
    return start, data


_, end = code('GSDeviceVK::EndPresent()')
address, publish = code('GSHeadless::NotePresented(GSTexture*)')
if not re.search(r'\bbl?\s+' + format(address, 'x') + r'\s', end):
    raise ValueError('no Vulkan headless presentation call')
if not re.search(r'<getenv@plt>.*<fcntl64@plt>.*<mmap64@plt>.*\bstlr\b.*'
                 r'<memcpy@plt>.*\bstlr\b', publish, re.S):
    raise ValueError('missing frame mapping, pixel copy or sequence publication')
print('PASS Vulkan -> NotePresented -> sealed frame mapping -> sequenced pixel copy')
