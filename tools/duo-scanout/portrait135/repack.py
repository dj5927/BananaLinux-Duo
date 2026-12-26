"""Retry only the compression stage on a native filesystem after read-back QA."""
import gzip
import hashlib
from pathlib import Path
import shutil
import sys

cache, output = map(Path, sys.argv[1:])
name = 'DuoLite-Front-Gpu136-PRIVATE-UNTESTED.img'
expected = '8331479cc3f6a8d01737d332d7d7ef8fd1168aa787fd3e0e95a00493a76caf58'
if (output/'RAW-SHA256.txt').read_text().split() != [expected, name]:
    raise ValueError('unexpected read-back receipt')
target = output/(name+'.gz')
partial = output/(name+'.gz.native-partial')
receipt = output/'SHA256SUMS.txt'
if target.exists() or receipt.exists():
    raise FileExistsError('existing output')
with (cache/name).open('rb') as src, partial.open('xb') as raw:
    with gzip.GzipFile(filename='', mode='wb', fileobj=raw, compresslevel=4, mtime=0) as zipped:
        shutil.copyfileobj(src, zipped, 1024*1024)
with gzip.open(partial,'rb') as f:
    if hashlib.file_digest(f,'sha256').hexdigest()!=expected:
        raise ValueError('uncompressed digest mismatch')
with partial.open('rb') as f:
    digest = hashlib.file_digest(f,'sha256').hexdigest()
partial.rename(target)
with receipt.open('x',encoding='ascii',newline='\n') as f:
    print(digest, target.name, sep='  ',file=f)
print('PASS Gpu136', digest)
