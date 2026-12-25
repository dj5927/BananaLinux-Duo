"""Exercise offline preload checks with synthetic files, no real kernel."""
from pathlib import Path
import json
import runpy
import tempfile

api=runpy.run_path(str(Path(__file__).with_name('preload-pins.py')))
check=api['check']
digest=api['digest']


def write(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(data)
    return path


def mismatch(root, path):
    original=path.read_bytes()
    path.write_bytes(original+b'drift')
    try:
        check(root)
    except ValueError:
        pass
    else:
        raise AssertionError('mutation accepted')
    finally:
        path.write_bytes(original)


with tempfile.TemporaryDirectory() as tmp:
    root=Path(tmp)
    modules=root/'lib/modules/7.2.6'
    manifest=write(root/'usr/libexec/banana/sm7750/early-preload-manifest.json',b'{}')
    indexes={k:digest(write(modules/k,k.encode())) for k in api['INDEXES']}
    names=['kernel/input.ko','kernel/touch.ko']
    for i,profile in enumerate(api['PROFILES']):
        folder=root/'usr/share/banana/sm7750/shared-profiles'/profile
        write(folder/'board',(profile+'\n').encode())
        files={n:digest(write(modules/n,n.encode())) for n in names[:i+1]}
        receipt=dict(profile=profile,release_scope=profile+'-rgds-v1',kernel_release='7.2.6',
                     status='owner-shared-external-only-preload-test-v1',
                     manifest_sha256=digest(manifest),module_files=files,module_indexes=indexes)
        write(folder/'preload.json',json.dumps(receipt).encode())
    assert check(root)=={Path('7.2.6')/n for n in names}
    for file in [manifest,folder/'board',*(modules/n for n in names+list(indexes))]:
        mismatch(root,file)
    print('PASS rejected manifest, board, shared and Plus-only module and index drift')
