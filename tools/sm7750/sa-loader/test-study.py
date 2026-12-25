"""Local negative tests, with no dependency on private kernel files."""
import importlib.util
from pathlib import Path
from tempfile import TemporaryDirectory
import slim


def load():
    spec = importlib.util.spec_from_file_location("pair", Path(__file__).with_name("pair-study.py"))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def rejects(fn, *args):
    try:
        fn(*args)
    except ValueError:
        return
    raise AssertionError("bad input accepted")


pair = load()
with TemporaryDirectory() as folder:
    root = Path(folder)
    blob = root/'bad'
    for data in (b'', b'x'*4096, b'hsqs'+bytes(4092)):
        blob.write_bytes(data)
        rejects(pair.inspect, blob)
    with blob.open('wb') as out:
        out.truncate(pair.SLOT+4096)
    rejects(pair.inspect, blob)
    link = root/'link'
    link.symlink_to(blob)
    rejects(pair.inspect, link)
    for data in (b'~Module signature appended~\n', bytes(64), b'\x7fELF\x02\x01'+bytes(58)):
        blob.write_bytes(data)
        rejects(slim.sections, blob)
    with blob.open('rb') as stream:
        rejects(pair.digest, stream, 0, 65)
print("PASS malformed, oversized, symlink, module signature, ELF identity and short read checks")
