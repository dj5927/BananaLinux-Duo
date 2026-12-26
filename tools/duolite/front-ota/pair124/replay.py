"""Offline Lite paired-image integration, ordinary files only. Python 3.11+."""
import hashlib
import io
import json
from pathlib import Path
import runpy
import shutil
import stat
import struct
import subprocess
import sys
import tarfile
import tempfile

HERE = Path(__file__).resolve().parent
BUILD, CACHE = map(Path, sys.argv[1:3])
pairs = {122:123, 125:127, 127:129, 129:130, 130:131, 131:133, 133:136, 136:137, 137:138, 138:140, 140:141, 141:142, 142:143, 143:145, 145:147, 147:148, 148:149, 149:150, 150:152, 152:165, 165:166, 166:167, 167:169, 169:170, 170:176, 176:177, 177:179, 179:181, 181:182}
modes = {f'--installed-{version}':version for version in pairs if version!=122}
modes.update({'--retry-130':127, '':122})
# Local rehearsal only. Permit skipped versions when both endpoints
# already have separately pinned lab images and use the installed client.
direct = {f'--installed-{start}-to-{end}':(start,end)
          for start in pairs for end in pairs.values()
          if start >= 130 and end > pairs[start]}
modes.update({name:path[0] for name,path in direct.items()})
mode = sys.argv[3] if len(sys.argv)==4 else ''
if sys.argv[3:] and (len(sys.argv)!=4 or not mode or mode not in modes):
    raise ValueError('expected BUILD CACHE ['+' | '.join(filter(None,modes))+']')
swap_client = mode == '--retry-130'
previous_version = modes[mode]
target_version = direct[mode][1] if mode in direct else pairs[previous_version]
retry_mode = swap_client or previous_version>=130
images = {
    182: ('Native182', 'f1fe508b26abbc6246b5002eaabfdc0b41a3f25b35c16c14dffce0c115adaa78'),
    181: ('Writer181', 'f2b0ffcb7129932b6f0bbe7eb5c8272810529d7507d36e9f95f3f597c803544f'),
    179: ('Pairs179', 'f8a23eceac7c55a66484c45824631b3f53239a04551ed5b9d6e14329bdd13b66'),
    177: ('Resume177', '920508d7e30f2b373e6552d8b6fd0ea3cc75e375e853a9ecde4301d7b2245baa'),
    176: ('Guest176', '1846065dfd65ee5e20163e4c42ff77dfe4799152ab79a8bb5e0a3222ebcd56e7'),
    170: ('Route170', 'ea7e026cf5d09d2a1d3ad188456f934de9b0183bffb6777c712d8f19584759df'),
    169: ('Profile169', '96e014832c94042edfe0efb46c14681ac0b7434c0ef50c23e57e0f9d8ec7d6bd'),
    167: ('Psp167', '0d23016c7d838d86c46a46a9dbda07fc633be048e4ab70cf86b6702a0723da92'),
    166: ('Strip166', '3f5dc6e1120bdd9e6ca76d8be622db83cca5dc2fe567cf87a82de6b64d42c97d'),
    165: ('Lead165', '7719a84809a8ca2435dd372a91d16674bb723c5c3e3ac0d10efcdb2bcc3f0971'),
    152: ('Flip152', 'e218f5d601fd8622389264ad049b73c2556314b5ee4b553752e0bbadc8ce858b'),
    150: ('Cadence150', 'bc35566300f6a5bf496c63cee43ac623888246263eefdce56b04c8610cf020dc'),
    149: ('Rows149', 'cf9695b3b2ad05232f46847118ea0bdab8b6df40d10bd018858f4c97c19a986f'),
    148: ('Gba148', 'e4e7cc8cfbfb0e4ccbfcd85bf001d3b96d6276eec23bf017751c0947234051ba'),
    147: ('Clock147', '868dc4d08469f9f2365a1907c1d380e9cdc5db216d01636da7db76560863c5a9'),
    145: ('Release145', 'f692de82455f89fdadc80b1f261f2acae9835209a48cab1fdace3e58c5fc8a8c'),
    143: ('Ready143', '967a71669d7c03c9f3b4c2d186fad39e1943fcebe2b972c6e350256163c01b6c'),
    142: ('Entry142', '9a0f3bd6458eeae7b967291767e1b3de05c5440a92e7dd5af7cf7946f1e50865'),
    141: ('Start141', '68d3b15c2a4665438a21e9ae8611b003e8ec1659890de57551355293e1fb5d76'),
    140: ('Arcade140', '02ba89332257416489020be700a11b31f434915286f4705865824a613950811f'),
    138: ('Face138', '94d70bac1c89cdfeea6b7ab899003c2db52f61918d9d455052cff6af69b353dc'),
    137: ('Select137', '17985f88afaa4ab361e3c44e32bfec3bb5c75fea4fe979f91049df7bc5fe0bfe'),
    136: ('Gpu136', '8331479cc3f6a8d01737d332d7d7ef8fd1168aa787fd3e0e95a00493a76caf58'),
    133: ('Clock133', 'c95412f3005207d51d5c11fca96395788bb94bc6a3f5762814d5102c56a6377d'),
    131: ('Focus131', 'edc291008ba415fcc517cd16bec1d986dedbaa6c33522112a075a7e1ece2a5b1'),
    130: ('Retry130', 'c48e0c84201bba10d12ad5a462024e6648e2228179f023ad993878d53cfe96d8'),
    122: ('Perf122', '5054d285344b3978bbec0fb8381091e05dd0a69f67c9e109d604e2893453b97b'),
    123: ('Pair123', '75d73ffd2768485f227eb1de52a903afc068ea782fa085b11330637f31188797'),
    125: ('Pad125', '7de1e21a312d92f27d6d196324b4fd713502c545cd0ef52af30ed6e8a0db74c7'),
    127: ('Priority127', 'd7c6325dbcc47e1faa79f06b4cbc21940ffd6ac9a3329ce7e29a3bf7921bdb3e'),
    129: ('Step129', '644367707bc35052a7d67670fd18f0d9042d3b8eaf09f7ba09396077c1552be5'),
}
IDENTITY = 'etc/banana/private-ota-identity.json'
DTB = 'sm6125-retroid-pocket-duo-lite.dtb'


def need(ok, message):
    if not ok:
        raise ValueError(message)


def digest(path):
    with path.open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def read_image(work, label, number, expected):
    raw = CACHE / f'DuoLite-Front-{label}-PRIVATE-UNTESTED.img'
    need(stat.S_ISREG(raw.lstat().st_mode), 'regular image required')
    root = work / f'{number}.sqfs'
    h = hashlib.sha256()
    start = 557056 * 512
    end = None
    with raw.open('rb') as stream, root.open('xb') as out:
        while chunk := stream.read(4 << 20):
            offset = stream.tell() - len(chunk)
            h.update(chunk)
            if offset == start:
                need(chunk[:4] == b'hsqs', 'missing squashfs')
                length = struct.unpack_from('<Q', chunk, 40)[0]
                need(0 < length <= 1 << 30, 'A overflow')
                end = start + ((length + 4095) // 4096) * 4096
            if end and offset < end:
                out.write(chunk[:end-offset])
    need(h.hexdigest() == expected, 'unexpected factory image')
    meta = json.loads(subprocess.check_output(['unsquashfs','-cat',root,IDENTITY]))
    need(meta['release'] == f'0.8.0.{number}-beta7' and meta['board'] == 'duolite'
         and meta['family'] == 'duolite-rgds-v1', 'wrong identity')
    need(meta['source_receipt_sha256'] == digest(BUILD/f'lite{number}'/'source.json'),
         'source receipt mismatch')
    print('PASS pinned image SHA256', label, root.stat().st_size)
    return raw, root, meta


def package(t, p, raw, root, meta):
    name = 'banana-duolite-rgds-' + t.version + '.update.tar'
    t.archive = t.d/name
    members = {'rootfs.squashfs':root}
    for key, source in [('Image','Image'), (DTB,'dtbs/qcom/'+DTB)]:
        members[key] = t.d/key
        subprocess.run(['mcopy','-i',str(raw)+'@@16777216','::/'+source,members[key]], check=True)
    for key, data in [('board',p.ota.FAMILY), ('family',p.ota.FAMILY),
                      ('VERSION',(t.version+'\n').encode())]:
        members[key] = t.d/key
        members[key].write_bytes(data)
    hashes = {k:dict(bytes=v.stat().st_size, sha256=digest(v)) for k,v in members.items()}
    members['sha256sums'] = t.d/'sha256sums'
    members['sha256sums'].write_text(''.join(hashes[k]['sha256']+'  '+k+'\n' for k in sorted(hashes)))
    with tarfile.open(t.archive,'w',format=tarfile.USTAR_FORMAT) as tar:
        for key, path in sorted(members.items()):
            item = tarfile.TarInfo(name[:-4]+'/'+key)
            item.size = path.stat().st_size
            with path.open('rb') as stream:
                tar.addfile(item, stream)
    m = dict(t.m, tag='v'+t.version, release=t.version, from_releases=[t.current],
             archive=dict(name=name, bytes=t.archive.stat().st_size, sha256=digest(t.archive)),
             members=hashes, owner_firmware_policy_sha256=t.policy,
             source_receipt_sha256=meta['source_receipt_sha256'])
    md, sig = t.sign(m)
    (t.d/(name+'.release-manifest.json')).write_bytes(md)
    (t.d/(name+'.release-manifest.sig')).write_bytes(sig)
    (t.d/'SHA256SUMS-duolite-rgds.txt').write_text(m['archive']['sha256']+'  '+name+'\n')
    rows = t.feed(m,md)
    for asset in rows[0]['assets']:
        asset['size'] = (t.d/asset['name']).stat().st_size
    (t.d/'api').write_text(json.dumps(rows))
    return m, md, sig


def write_slot(qa, stage, member):
    target = stage.parent/'regular-slot-b'
    size = member['bytes']
    with target.open('xb') as out:
        out.seek(size)
        out.write(b'Z'*64)
    shell = """set -eu
i=0
cut=$6
private_still_same() { i=$((i+1)); [ "$i" != "$cut" ]; }
fail() { echo "$*" >&2; exit 1; }
status() { echo "$*"; }
hash_of() { sha256sum "$1" | cut -d' ' -f1; }
uncache() { :; }
. "$1"
leaf_copy_verified_root "$2" "$3" "$4" "$5"
"""
    cmd = ['sh','-c',shell,'test',qa/'duolite-leaf-root-writer',stage/'rootfs.squashfs',
           target,str(size),member['sha256']]
    result = subprocess.run(cmd+['3'],capture_output=True)
    need(result.returncode == 1 and b'changed before inactive root chunk' in result.stderr,
         'card change did not abort write')
    with target.open('rb') as check, (stage/'rootfs.squashfs').open('rb') as src:
        need(check.read(16<<20) == src.read(16<<20) and check.read(4096) == bytes(4096),
             'unexpected interrupted extent')
    subprocess.run(cmd+['0'],check=True,stdout=subprocess.PIPE)
    with target.open('rb') as check:
        check.seek(size)
        need(check.read() == b'Z'*64, 'overrun')
    print('PASS interrupted write, retry, read-back, sentinel',size)

def download(online, t, index, url):
    archive = t.archive
    total = archive.stat().st_size
    part = archive.parent/'partial'
    cut = 3 * 256 * 1024
    offsets = []

    for client, size in [(online.HTTP(),total), (online.DirectHTTP(),online.F.feed.MAX_ARCHIVE+1)]:
        try:
            client.transfer(url,part,size,lambda _:None)
        except ValueError as error:
            need(str(error) == 'archive size outside policy', 'unexpected limit error')
        else:
            raise ValueError('archive limit lost')

    class Offline(online.DirectHTTP):
        def request(self, target, offset=0):
            online.exact_url(target)
            if target != url:
                path = index if target == online.FEED else t.d/target.rsplit('/',1)[1]
                response = path.open('rb')
                response.status = 200
                return response
            offsets.append(offset)
            if retry_mode and len(offsets)==2:
                with archive.open('rb') as stream:
                    stream.seek(offset)
                    response = io.BytesIO(stream.read(cut))
                response.status = 206
                response.headers = {'Content-Range':f'bytes {offset}-{total-1}/{total}'}
                return response
            if not offset:
                with archive.open('rb') as stream:
                    response = io.BytesIO(stream.read(cut))
                response.status = 200
            else:
                response = archive.open('rb')
                response.seek(offset)
                response.status = 206
                start = offset + int(len(offsets) == 2)
                response.headers = {'Content-Range':f'bytes {start}-{total-1}/{total}'}
            return response

    updates = t.d/'updates'
    updates.mkdir(mode=0o700)

    def trust(md,sig):
        return dict(release_key=t.pk, pinned_key_sha256=t.pin,
                    installed_policy_sha256=t.policy, work_parent=t.d)

    controller = online.DirectController(updates,Offline(),'duolite',t.current,'on',trust)
    need(controller.check()['latest'] == t.version, 'unexpected version')
    part = updates/online.PARTIAL/archive.name
    for reason in ((None,) if retry_mode else ('download stopped before signed size','bad resumed range',None)):
        try:
            final = controller.download()
        except ValueError as error:
            need(str(error) == reason and part.stat().st_size == cut, 'partial transfer failed')
        else:
            need(reason is None, 'accepted invalid transfer')
    need(offsets == [0,cut,2*cut if retry_mode else cut], 'unexpected resume sequence')
    print(f'PASS {130 if swap_client else previous_version} client, two interruptions, automatic resume' if retry_mode else
          'PASS interrupted download, invalid range rejected, valid range resumed')
    need(online.list_direct(updates,t.current,trust,lambda:None) == [(final,t.version)],
         'downloaded package not listed')
    return final


def check_pin(root, fixture, t):
    def read(name):
        return subprocess.check_output(['unsquashfs','-cat',root,'etc/banana/leaf-ota-'+name])

    need(read('enabled') == fixture['online'].MARKER, 'bootstrap disabled')
    cfg = json.loads(read('profile.json'))
    with tempfile.TemporaryDirectory(dir=t.d) as folder:
        pin = fixture['p'].key_fingerprint(read('release-public.pem'),Path(folder))
    need(pin == cfg['release_key_sha256'] and pin != t.pin, 'installed release pin')
    return pin


def main(work):
    def load(number):
        label, pin = images[number]
        return read_image(work,label,number,pin)

    print(f'Checking installed {previous_version} -> {target_version}')
    oldraw, oldroot, old = load(previous_version)
    raw, root, new = load(target_version)
    for field in ('owner_id','layout','key_sha256','mode','owner_firmware_receipt_sha256'):
        need(old[field] == new[field], 'identity drift: '+field)
    qa = work/'qa'
    shutil.copytree(BUILD/f'lite{previous_version}'/'qa-ota',qa,ignore=shutil.ignore_patterns('__pycache__'))
    for path in qa.iterdir():
        if path.is_file() and not path.name.startswith('test'):
            path.write_bytes(subprocess.check_output(['unsquashfs','-cat',oldroot,
                                                      'usr/libexec/banana/'+path.name]))
    client = qa/'duolite-leaf-online'
    if previous_version != 122:
        # Exercise the shipped client without applying any patches.
        successor = subprocess.check_output(['unsquashfs','-cat',root,
                                             'usr/libexec/banana/duolite-leaf-online'])
        expected = client.read_bytes()
        if previous_version == 129:
            update = runpy.run_path(str(HERE.parent/'transport130/apply.py'))['update']
            expected = update(expected.decode()).encode()
        need(expected == successor, 'unexpected transport change across versions')
    else:
        source = client.read_text()
        for before, after, count in runpy.run_path(str(HERE.parent/'fix.py'))['transport']:
            need(source.count(before) == count, 'unexpected installed transport')
            source = source.replace(before, after)
        installed = subprocess.check_output(['unsquashfs','-cat',CACHE/'root-Ota124.squashfs',
                                             'usr/libexec/banana/duolite-leaf-online'])
        need(source.encode() == installed, '124 installed transport mismatch')
        client.write_bytes(installed)
    if swap_client:
        # Keep the 127 -> 129 signed fixture. Swap only the transport in the temporary QA tree.
        update = runpy.run_path(str(HERE.parent/'transport130/apply.py'))['update']
        installed = subprocess.check_output(['unsquashfs','-cat',CACHE/'root-Retry130.squashfs',
                                             'usr/libexec/banana/duolite-leaf-online'])
        need(update(client.read_text()).encode() == installed, '130 installed transport mismatch')
        client.write_bytes(installed)
    fixture = runpy.run_path(str(qa/'test-direct-prebuilt-root.py'))
    t = fixture['Tests']()
    t.setUp()
    try:
        need(check_pin(oldroot,fixture,t) == check_pin(root,fixture,t), 'release pin changed')
        t.current, t.version = old['release'], new['release']
        t.policy = old['owner_firmware_receipt_sha256']
        m, md, sig = package(t,fixture['p'],raw,root,new)
        index = t.d/'compact'
        previous = t.d/'empty'
        previous.write_text('[]')
        subprocess.run([sys.executable,'-B',HERE.parent/'index96.py','--policy',qa,
                        '--previous',previous,'--api',t.d/'api','--assets',t.d,'--key',t.pub,
                        '--pin',t.pin,'--firmware-policy',t.policy,'--current',t.current,
                        '--output',index],check=True)
        rows = json.loads(index.read_bytes())
        f = fixture['f']
        for version, signature in [(t.version,sig),(t.current,bytes(64))]:
            try:
                f.verify_release_metadata(rows,'duolite',version,'on',md,signature,t.pk,
                    t.pin,t.policy,t.d,profile=f.DIRECT_PROFILE)
            except ValueError:
                continue
            raise ValueError('replay or invalid signature accepted')
        temp = download(fixture['online'],t,index,rows[0]['assets'][0]['browser_download_url'])
        t.archive.unlink()
        temp.rename(t.archive)
        stage = t.d/'stage'
        _, verified = f.verify_direct_package(rows,'duolite',t.current,'on',md,sig,
            t.pk,t.pin,t.policy,t.archive,stage,t.d)
        need(verified == m, 'manifest changed')
        print('PASS compact index, signature rejection, replay rejection, full extraction')
        write_slot(qa,stage,m['members']['rootfs.squashfs'])
        boot = work/'boot-test'
        boot.mkdir()
        runpy.run_path(str(HERE.parent/'test-factory.py'))['replay'](
            oldraw,qa/'update-duolite-boot',boot,stage)
    finally:
        t.tearDown()


if __name__ == '__main__':
    tempfile.tempdir = '/dev/shm'
    with tempfile.TemporaryDirectory() as tmp:
        main(Path(tmp))
