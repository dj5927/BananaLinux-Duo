"""Preserve the exact early module set of both trusted private profiles."""
from pathlib import Path
import hashlib
import json
import sys

PROFILES = ('retroid-duo', 'retroid-duo-lite-plus')
INDEXES = {'modules.alias.bin','modules.dep.bin','modules.dep','modules.builtin','modules.builtin.bin'}


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


def digest(path):
    with path.open('rb') as f:
        return hashlib.file_digest(f,'sha256').hexdigest()


def check(root):
    root = root.resolve(strict=True)
    modules = root/'lib/modules/7.2.6'
    require(root != Path('/') and modules.resolve(strict=True)==modules, 'offline root only')
    manifest = root/'usr/libexec/banana/sm7750/early-preload-manifest.json'
    pinned = set()
    for profile in PROFILES:
        folder = root/'usr/share/banana/sm7750/shared-profiles'/profile
        receipt = folder/'preload.json'
        require(receipt.resolve(strict=True)==receipt and
                (folder/'board').read_bytes()==(profile+'\n').encode(), 'wrong profile')
        data=json.loads(receipt.read_bytes())
        require(data['profile']==profile and data['release_scope']==profile+'-rgds-v1' and
                data['kernel_release']=='7.2.6' and data['status']=='owner-shared-external-only-preload-test-v1' and
                data['manifest_sha256']==digest(manifest), 'wrong preload receipt')
        files=data['module_files']
        require(files and set(data['module_indexes'])==INDEXES, 'missing preload inventory')
        for name in files:
            require(name.startswith('kernel/') and name.endswith('.ko'), 'unexpected module')
        for name, expected in (files | data['module_indexes']).items():
            path=modules/name
            require('..' not in Path(name).parts and path.resolve(strict=True)==path and
                    path.is_relative_to(modules) and path.is_file() and digest(path)==expected,
                    profile+' preload mismatch: '+name)
        pinned.update(Path('7.2.6')/name for name in files)
    print('PASS both preload receipts, module indexes and',len(pinned),'unique pinned modules')
    return pinned


if __name__=='__main__':
    paths=check(Path(sys.argv[1]))
    if len(sys.argv)==3:
        with Path(sys.argv[2]).open('x') as f:
            json.dump(sorted(map(str,paths)),f)
