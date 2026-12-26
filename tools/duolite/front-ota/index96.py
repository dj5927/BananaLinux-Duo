"""Build a proposed compact Lite index offline from downloaded GitHub assets."""
import argparse
import importlib.util
import json
from pathlib import Path
import tempfile


def load_policy(directory):
    path = directory / 'duo-signed-online-foundation.py'
    spec = importlib.util.spec_from_file_location('lite_index_policy', path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def require(condition, reason):
    if not condition:
        raise ValueError(reason)


def build(p, previous, release, assets, current, public_key, pin, firmware_policy):
    feed = p.feed
    candidate = p.signed_candidate(release, 'duolite')
    require(candidate is not None, 'incomplete or foreign GitHub release')
    rank, selected = candidate
    for row in previous:
        old = p.signed_candidate(row, 'duolite')
        require(old is not None and old[0] < rank, 'invalid history or non-increasing release')
    name = selected['file']
    sums = feed.board_policy('duolite')['checksum']
    required = [name, sums, name+'.release-manifest.json', name+'.release-manifest.sig']
    entries = {}
    for asset in release['assets']:
        filename = asset.get('name')
        if filename not in required:
            continue
        require(asset.get('state') == 'uploaded' and filename not in entries, 'invalid upload')
        path = assets / filename
        require(path.is_file() and not path.is_symlink() and path.stat().st_size == asset['size'],
                'local size differs from GitHub')
        entries[filename] = {k:asset[k] for k in ('size','browser_download_url')}
    require(set(entries) == set(required), 'expected four uploaded GitHub assets')
    body = release.get('body') or ''
    require(isinstance(body, str), 'invalid release notes')
    compact = {k:release[k] for k in ('tag_name','draft','prerelease')}
    compact.update(body=body, assets=[entries[k] for k in required])
    encoded = (json.dumps([compact,*previous], ensure_ascii=False, allow_nan=False, indent=2)+'\n').encode()
    require(len(encoded) <= feed.MAX_FEED, 'index exceeds client size limit')
    read = p.private.regular_bytes
    with tempfile.TemporaryDirectory() as work:
        chosen, manifest = p.verify_release_metadata(
            json.loads(encoded), 'duolite', current, 'on',
            read(assets/required[2],16384), read(assets/required[3],64),
            public_key, pin, firmware_policy, Path(work), profile=p.DIRECT_PROFILE)
        require(chosen == selected, 'compact and API selections differ')
        require(feed.checksum_for(read(assets/sums,feed.MAX_SELECTION),'duolite',name) ==
                manifest['archive']['sha256'], 'checksum disagrees with signed archive')
        p.verify_direct_downloaded_file(assets/name, manifest)
    return encoded


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    for field in ('policy','previous','api','assets','key','output'):
        parser.add_argument('--'+field, type=Path, required=True)
    for field in ('current','pin','firmware-policy'):
        parser.add_argument('--'+field, required=True)
    args = parser.parse_args()
    p = load_policy(args.policy.resolve())
    api = p.feed.load_feed(args.api)
    require(len(api)==1, 'supply one GitHub release inside an array')
    data = build(p,p.feed.load_feed(args.previous),api[0],args.assets.resolve(),
                 args.current,p.private.regular_bytes(args.key,8192),args.pin,args.firmware_policy)
    with args.output.open('xb') as output:
        output.write(data)
