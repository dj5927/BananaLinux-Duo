"""Tiny memory-backed cases. Never write to either slot."""
from io import BytesIO
import hashlib
from pathlib import Path
import runpy
from tempfile import TemporaryDirectory
from inventory import compare

check = runpy.run_path(str(Path(__file__).with_name('read-image.py')))['check_regions']


def sha(b):
    return hashlib.sha256(b).hexdigest()


def reject(fn, *args):
    try:
        fn(*args)
    except ValueError:
        return
    raise AssertionError('accepted invalid fixture')


a = b'one'
b = b'two!'
pins = [('A', len(a), sha(a)), ('B', len(b), sha(b))]
image = a.ljust(8, b'\0') + b.ljust(8, b'\0')
check(BytesIO(image), pins, 8)
for i in range(len(image)):
    reject(check, BytesIO(image[:i]), pins, 8)
    reject(check, BytesIO(image[:i] + bytes([image[i] ^ 1]) + image[i+1:]), pins, 8)
reject(check, BytesIO(image[8:] + image[:8]), pins, 8)
with TemporaryDirectory() as tmp:
    root = Path(tmp)
    files = {}
    inputs = []
    for i, count in enumerate((1, 18)):
        base = root / str(i)
        (base/'firmware').mkdir(parents=True)
        records = {}
        inputs.append((base, records))
        for j in range(count):
            name = f'{i}-{j}'
            (base/'firmware'/name).write_bytes(name.encode())
            files[name] = sha(name.encode())
            records[name] = {'sha256': files[name]}
    compare(files, inputs)
    reject(compare, dict(files, extra='unrecorded'), inputs)
    reject(compare, files, inputs + [inputs[1]])
    reject(compare, dict(files, **{'0-0': sha(b'bad')}), inputs)
    (inputs[0][0]/'firmware/0-0').write_bytes(b'changed')
    reject(compare, files, inputs)
print('PASS 33 bad slot layouts and 4 mismatched input sets rejected')
