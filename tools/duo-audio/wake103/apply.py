"""Apply only to the exact Pad98 Lite menu audio source."""
from hashlib import sha256
from pathlib import Path
import subprocess
import sys

source = Path(sys.argv[1])
data = source.read_bytes()
if sha256(data).hexdigest() != '123580260bcc11f9809b525ed1b83a8e9ba4dcaf18564a79cd9230230f76b859':
    raise ValueError('expected Pad98 sound.cpp')
patch = Path(__file__).with_name('wake.patch')
result = subprocess.check_output(
    ['patch', '--batch', '--silent', '--fuzz=0', '-o', '-', str(source.resolve())],
    input=patch.read_bytes())
if sha256(result).hexdigest() != 'fc0398dc459222fad7a15c2cdb793c7732f297892ff400bd49280971586dadb9':
    raise ValueError('unexpected patched output')
with Path(sys.argv[2]).open('xb') as f:
    f.write(result)
