#!/usr/bin/env python3
"""SD settings snapshots; validated, staged restores applied before the UI boots.

Only regular, allowlisted settings files are copied. ROM/save/media binds and
device installation metadata are never part of a snapshot or restore.
"""
import errno
import fcntl
from functools import lru_cache
import hashlib
import io
import json
import os
from pathlib import Path, PurePosixPath
import shutil
import stat
import subprocess
import sys
import tarfile
import time
import uuid

DATA = Path('/data')
RUN = Path('/run/banana')
MEDIA = Path('/run/sd2')
TOOLS = Path('/usr/libexec/banana')
BOARD = Path('/etc/banana/board')
VERSION = Path('/etc/banana/version')
MOUNTINFO = Path('/proc/self/mountinfo')
SYS_BLOCK = Path('/sys/dev/block')
LITE_SKIP_PARTS = {
    'rom', 'roms', 'bios', 'firmware', 'saves', 'save', 'savefiles', 'savedata', 'savestates',
    'states', 'stateslots', 'backup', 'backups', 'memcards', 'cards', 'screenshots', 'screens',
    'downloads', 'logs', 'updates', 'ota', 'runtime', 'bin', 'cores', 'cache', '.cache',
    'cachedata', 'shadercache', 'textures', 'memory', 'ppsspp_state', 'pspstate', 'sysscreens',
    'thumbnails', 'playlists', 'collections', '__pycache__', 'saved-games', 'save-games',
}
LITE_MEDIA_SUFFIXES = {
    '.sav', '.srm', '.dsv', '.dss', '.state', '.ss', '.mcd', '.mcr', '.psv', '.sps', '.nds',
    '.gba', '.gb', '.gbc', '.3ds', '.cia', '.chd', '.iso', '.bin', '.zip', '.gz', '.7z',
    '.img', '.so', '.rom', '.z64', '.sfc', '.smc', '.exe', '.sh', '.py', '.pce', '.db',
    '.db-wal', '.sqlite', '.sqlite3', '.log', '.tmp',
}
LITE_CONFIG_SUFFIXES = {'.conf', '.cfg', '.ini', '.opt', '.rmp', '.json', '.yaml',
                        '.yml', '.xml', '.toml', '.cnf', '.txt', '.glsl', '.slang', '.glslp', '.slangp'}
LITE_THEME_SUFFIXES = {'.png', '.jpg', '.jpeg', '.webp', '.svg', '.bmp', '.gif', '.ttf', '.otf', '.wav'}
LITE_APP_CONFIG = {'.config', 'config'}
ROOTS = {'banana', 'retroarch', 'drastic', 'bananads', 'superdrastic',
         'bananafront', 'mame-gnw', 'home'}
LIMIT = 2 * 1024**3
FILE_LIMIT = 512 * 1024**2
COUNT_LIMIT = 30000
EXCLUDE = {'banana/emmc-install.conf', 'banana/machine-id', 'banana/logs',
           'banana/updates', 'banana/downloads', 'banana/backups',
           'banana/settings-restore-result.txt', 'home/.cache'}


def is_lite():
    return BOARD.read_text().strip() == 'duolite'


def media_root():
    return DATA if is_lite() else MEDIA


def lite_settings_path(parts, directory=False):
    # A conservative, separate Lite scope. No code, runtime, media,
    # app datasets, arbitrary hidden folders or backup journals.
    parts = tuple(x.casefold() for x in parts)
    if any(x in LITE_SKIP_PARTS or (x.startswith('.') and not (i == 1 and parts[0] == 'home' and x == '.config'))
           or x.endswith(('.cache', '.bak', '.old', '-backup', '-backups', '~')) for i, x in enumerate(parts[1:], 1)):
        return False
    name = parts[-1]
    suffix = PurePosixPath(name).suffix
    if parts[0] == 'home' and (len(parts) < 2 or parts[1] not in LITE_APP_CONFIG):
        return directory and len(parts) == 1
    if parts[:2] == ('banana', 'easyemu') and len(parts) >= 3 and parts[2] != 'userdata':
        return False
    if parts[:4] == ('banana', 'easyemu', 'userdata', 'dreamcast') and 'data' in parts[4:]:
        return False
    if directory:
        return True
    if suffix in LITE_MEDIA_SUFFIXES:
        return False
    if parts == ('banana', 'backlight') or parts == ('banana', 'game-titles.tsv'):
        return True
    if parts[:2] in (('banana', 'themes'), ('banana', 'shaders')):
        return suffix in LITE_CONFIG_SUFFIXES | LITE_THEME_SUFFIXES
    return suffix in LITE_CONFIG_SUFFIXES


@lru_cache(maxsize=1)
def excluded_paths():
    for ln in (TOOLS / 'emmc-media').read_text().splitlines():
        if ln.startswith("MAP='"):
            return EXCLUDE | {x.split(':')[1] for x in ln[5:-1].split()}
    raise RuntimeError('Game media exclusions are unavailable.')


def settings_path(name, directory=False):
    if (not isinstance(name, str) or '\\' in name or len(name) > 1024
            or any(ord(ch) < 32 for ch in name)):
        return False
    p = PurePosixPath(name)
    if p.is_absolute() or str(p) != name or any(x in ('', '.', '..') for x in p.parts):
        return False
    if not p.parts or p.parts[0] not in ROOTS:
        return False
    # /data is normally exFAT. Uppercase aliases must not bypass the media or
    # installation-metadata exclusions on a case-insensitive filesystem.
    folded = name.casefold()
    lite = is_lite()
    excludes = EXCLUDE if lite else excluded_paths()
    if any(folded == x.casefold() or folded.startswith(x.casefold() + '/') for x in excludes):
        return False
    # The installed emulator runtime is replaceable; only its user config belongs here.
    if lite:
        return lite_settings_path(p.parts, directory)
    if folded.startswith('banana/easyemu/') and not folded.startswith('banana/easyemu/userdata/'):
        return False
    if any(x.casefold() in ('.cache', '__pycache__') for x in p.parts):
        return False
    return True


def status(value):
    RUN.mkdir(parents=True, exist_ok=True)
    atomic(RUN / 'userdata-status', (value + '\n').encode())


def atomic(path, content):
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(path.name + '.new-' + uuid.uuid4().hex)
    try:
        with tmp.open('xb') as f:
            f.write(content)
            f.flush()
            os.fsync(f.fileno())
        os.replace(tmp, path)
    finally:
        tmp.unlink(missing_ok=True)


def safe_target(root, name):
    p = root
    if root.is_symlink():
        raise RuntimeError('A settings directory is a symbolic link.')
    for part in PurePosixPath(name).parts:
        p = p / part
        if p.is_symlink():
            raise RuntimeError('Symbolic links cannot be backed up or restored: ' + name)
    return p


def digest(path):
    h = hashlib.sha256()
    with path.open('rb') as f:
        for b in iter(lambda: f.read(1024 * 1024), b''):
            h.update(b)
    return h.hexdigest()


def lite_identity(rows, verify_profile=False):
    bad = 'The boot SD data partition is unavailable or read-only.'
    mounts = [r for r in rows if r[4] == str(DATA)]
    root = [r for r in rows if r[4] == '/']
    if (len(mounts) != 1 or len(root) != 1 or DATA.is_symlink() or
            (RUN / 'data-failed').exists() or any(r[4].startswith(str(DATA) + '/') for r in rows)):
        raise RuntimeError(bad)
    row = mounts[0]
    sep = row.index('-')
    if row[3] != '/' or row[sep+1] != 'exfat' or 'rw' not in row[5].split(',') or 'rw' not in row[sep+3].split(','):
        raise RuntimeError(bad)
    if verify_profile:
        try:
            if subprocess.check_output([str(TOOLS / 'duolite-sd-profile')], timeout=5).strip() not in (b'a', b'b'):
                raise RuntimeError(bad)
        except (OSError, subprocess.SubprocessError):
            raise RuntimeError(bad) from None
    data_path = (SYS_BLOCK / row[2]).resolve(strict=True)
    root_path = (SYS_BLOCK / root[0][2]).resolve(strict=True)
    disk = data_path.parent
    if (disk.name != 'mmcblk0' or data_path.name != 'mmcblk0p4' or
            root_path.parent != disk or root_path.name not in ('mmcblk0p2', 'mmcblk0p3') or
            (data_path / 'partition').read_text().strip() != '4' or
            (disk / 'device/type').read_text().strip() != 'SD' or
            not {'PARTNAME=banana-data', 'PARTNAME=banana-new'} & set((data_path / 'uevent').read_text().splitlines())):
        raise RuntimeError(bad)
    return {key: (disk / path).read_text().strip() for key, path in
            (('cid', 'device/cid'), ('seq', 'diskseq'), ('dev', 'dev'))} | {
                'mount': row[2], 'mount_id': row[0], 'board': 'duolite'}


def sd_identity(verify_profile=False):
    rows = [ln.split() for ln in MOUNTINFO.read_text().splitlines()]
    if is_lite():
        return lite_identity(rows, verify_profile)
    rows = [r for r in rows if r[4] == str(MEDIA)]
    if len(rows) != 1 or rows[0][rows[0].index('-') + 1] not in ('vfat', 'exfat', 'ntfs3'):
        raise RuntimeError('Insert a writable FAT32, exFAT or NTFS game SD after booting eMMC.')
    part = (SYS_BLOCK / rows[0][2]).resolve()
    disk = part.parent if (part / 'partition').exists() else part
    if (disk / 'device/type').read_text().strip() != 'SD':
        raise RuntimeError('Settings backup requires a removable game SD.')
    return {k: (disk / p).read_text().strip() for k, p in
            (('cid', 'device/cid'), ('seq', 'diskseq'), ('dev', 'dev'))} | {'mount': rows[0][2]}


def same_sd(identity):
    if sd_identity() != identity:
        raise RuntimeError('The SD changed. Check the card and try again.')


def backup_dir():
    return safe_target(media_root(), 'banana/backups/settings')


def selected_files():
    for root in sorted(ROOTS):
        base = DATA / root
        if not base.is_dir() or base.is_symlink():
            continue
        for directory, dirs, files in os.walk(base, followlinks=False):
            d = Path(directory)
            dirs[:] = sorted(x for x in dirs if not (d/x).is_symlink() and
                             # easyemu's ancestor is allowed to reach userdata.
                             (settings_path(str((d/x).relative_to(DATA)), directory=True) or
                              str((d/x).relative_to(DATA)) in ('banana/easyemu', 'banana/easyemu/userdata')))
            for name in sorted(files):
                p = d / name
                rel = str(p.relative_to(DATA))
                if settings_path(rel) and not p.is_symlink() and stat.S_ISREG(p.lstat().st_mode):
                    yield rel, p


def validate_manifest(m):
    if m.get('schema') != 1 or m.get('board') != BOARD.read_text().strip():
        raise RuntimeError('This backup is not for this handheld model.')
    files = m.get('files')
    if not isinstance(files, dict) or not files or len(files) > COUNT_LIMIT:
        raise RuntimeError('Invalid settings backup file count.')
    total = 0
    folded = set()
    for name, item in files.items():
        if not settings_path(name) or not isinstance(item, dict):
            raise RuntimeError('Backup contains a forbidden settings path.')
        key = name.casefold()
        if key in folded:
            raise RuntimeError('Backup contains conflicting filenames.')
        folded.add(key)
        n = item.get('size')
        h = item.get('sha256', '')
        if type(n) is not int or not 0 <= n <= FILE_LIMIT or len(h) != 64 or any(c not in '0123456789abcdef' for c in h):
            raise RuntimeError('Invalid settings backup file metadata.')
        total += n
    if total > LIMIT:
        raise RuntimeError('Settings backup exceeds 2 GiB.')
    return files


def read_archive(path, destination=None):
    # No extractall: paths, types, sizes, duplicates and content hashes are checked.
    source = {'fileobj': path} if hasattr(path, 'read') else {'name': path}
    with tarfile.open(mode='r:gz', **source) as tf:
        members = {}
        total = 0
        for item in tf:
            if not item.isfile() or item.name in members or len(members) > COUNT_LIMIT:
                raise RuntimeError('Invalid or duplicate backup entry.')
            if item.name != 'manifest.json' and (not item.name.startswith('data/') or not settings_path(item.name[5:])):
                raise RuntimeError('Backup contains a forbidden archive path.')
            if not 0 <= item.size <= (8 * 1024**2 if item.name == 'manifest.json' else FILE_LIMIT):
                raise RuntimeError('Backup entry is too large.')
            total += item.size
            if total > LIMIT + 8 * 1024**2:
                raise RuntimeError('Backup is too large.')
            members[item.name] = item
        if 'manifest.json' not in members:
            raise RuntimeError('Backup manifest is missing.')
        m = json.load(tf.extractfile(members['manifest.json']))
        files = validate_manifest(m)
        if set(members) != {'manifest.json'} | {'data/' + x for x in files}:
            raise RuntimeError('Backup manifest and contents do not match.')
        for name, expected in sorted(files.items(), key=lambda item: members['data/' + item[0]].offset_data):
            item = members['data/' + name]
            if item.size != expected['size']:
                raise RuntimeError('Backup file size mismatch.')
            h = hashlib.sha256()
            out = None
            try:
                if destination:
                    p = safe_target(destination, name)
                    p.parent.mkdir(parents=True, exist_ok=True)
                    out = p.open('xb')
                with tf.extractfile(item) as src:
                    for b in iter(lambda: src.read(1024 * 1024), b''):
                        h.update(b)
                        if out:
                            out.write(b)
                if out:
                    out.flush()
                    os.fsync(out.fileno())
            finally:
                if out:
                    out.close()
            if h.hexdigest() != expected['sha256']:
                raise RuntimeError('Backup checksum verification failed.')
        return m


def file_stamp(info):
    return (info.st_dev, info.st_ino, info.st_mode, info.st_size, info.st_mtime_ns, info.st_ctime_ns)


def regular_reader(path):
    before = path.lstat()
    if not stat.S_ISREG(before.st_mode) or before.st_nlink != 1:
        raise RuntimeError('A settings file is not a regular single-link file.')
    fd = os.open(path, os.O_RDONLY | os.O_CLOEXEC | os.O_NOFOLLOW | os.O_NONBLOCK)
    if file_stamp(os.fstat(fd)) != file_stamp(before):
        os.close(fd)
        raise RuntimeError('Settings changed during backup. Close games and try again.')
    return os.fdopen(fd, 'rb')


def add_lite_file(tf, name, path, initial):
    class Reader:
        def __init__(self, f):
            self.f = f
            self.h = hashlib.sha256()
        def read(self, count):
            buf = self.f.read(count)
            self.h.update(buf)
            return buf
    path = safe_target(DATA, name)
    with regular_reader(path) as f:
        src = Reader(f)
        info = tarfile.TarInfo('data/' + name)
        info.size = initial.st_size
        info.mtime = int(initial.st_mtime)
        info.mode = 0o600
        tf.addfile(info, src)
        if file_stamp(initial) != file_stamp(os.fstat(f.fileno())) or file_stamp(initial) != file_stamp(path.lstat()):
            raise RuntimeError('Settings changed during backup. Close games and try again.')
    return src.h.hexdigest()


def flush_lite(path):
    # Only the active p4, not every mounted disk. exFAT may not fsync directories.
    import ctypes
    fd = os.open(path, os.O_RDONLY | os.O_DIRECTORY | os.O_CLOEXEC | os.O_NOFOLLOW)
    try:
        try:
            os.fsync(fd)
        except OSError as exc:
            if exc.errno not in (errno.EINVAL, errno.ENOTSUP):
                raise
            if ctypes.CDLL(None, use_errno=True).syncfs(fd):
                error = ctypes.get_errno()
                raise OSError(error, os.strerror(error))
    finally:
        os.close(fd)


def flush_data():
    if is_lite():
        flush_lite(DATA)
    else:
        os.sync()


def rotate_lite(folder, tmp, identity):
    latest = safe_target(folder, 'latest.tar.gz')
    previous = safe_target(folder, 'previous.tar.gz')
    for old in (latest, previous):
        if os.path.lexists(old):
            if not stat.S_ISREG(old.lstat().st_mode) or old.lstat().st_nlink != 1:
                raise RuntimeError('An existing settings backup is not a regular file.')
    preserved = None
    published = False
    try:
        if latest.exists():
            # Do not replace a known previous copy with an invalid or foreign latest.
            with regular_reader(latest) as source:
                read_archive(source)
                source.seek(0)
                stamp = file_stamp(os.fstat(source.fileno()))
                preserved = folder / ('previous-preserved-' + uuid.uuid4().hex + '.tar.gz')
                with preserved.open('xb') as out:
                    shutil.copyfileobj(source, out, 1024 * 1024)
                    out.flush(); os.fsync(out.fileno())
                if file_stamp(latest.lstat()) != stamp:
                    raise RuntimeError('Settings changed during backup. Close games and try again.')
        flush_lite(folder)
        same_sd(identity)
        os.replace(tmp, latest)
        published = True
        flush_lite(folder)
        if preserved is not None:
            same_sd(identity)
            safe_target(folder, 'previous.tar.gz')
            os.replace(preserved, previous)
            flush_lite(folder)
    finally:
        # If latest may have committed, leave the validated older bytes recoverable.
        # Never walk a replacement mount during cleanup.
        if preserved is not None and not published:
            same_sd(identity)
            preserved.unlink(missing_ok=True)


def make_backup(identity):
    same_sd(identity)
    folder = backup_dir()
    folder.mkdir(parents=True, exist_ok=True)
    tmp = folder / ('snapshot-' + uuid.uuid4().hex + '.tmp')
    files = {}
    total = 0
    try:
        lite = is_lite()
        last_status = 0.0
        with tmp.open('xb') as archive, tarfile.open(fileobj=archive, mode='w:gz', compresslevel=3) as tf:
            for name, path in selected_files():
                if not lite or time.monotonic() - last_status >= 1:
                    same_sd(identity)
                    if lite:
                        status('copying')
                    last_status = time.monotonic()
                before = path.lstat() if lite else path.stat()
                total += before.st_size
                if before.st_size > FILE_LIMIT or total > LIMIT or len(files) >= COUNT_LIMIT:
                    raise RuntimeError('Settings backup is too large (2 GiB total, 512 MiB per file).')
                if lite:
                    h = add_lite_file(tf, name, path, before)
                else:
                    h = digest(path)
                    tf.add(path, arcname='data/' + name, recursive=False)
                after = path.lstat() if lite else path.stat()
                if (before.st_size, before.st_mtime_ns, before.st_ino) != (after.st_size, after.st_mtime_ns, after.st_ino):
                    raise RuntimeError('Settings changed during backup. Close games and try again.')
                files[name] = dict(size=before.st_size, sha256=h)
            m = dict(schema=1, board=BOARD.read_text().strip(),
                     version=VERSION.read_text().strip(), created=time.strftime('%Y-%m-%d %H:%M:%S UTC', time.gmtime()), files=files)
            validate_manifest(m)
            raw = json.dumps(m, ensure_ascii=False).encode()
            info = tarfile.TarInfo('manifest.json'); info.size = len(raw)
            tf.addfile(info, io.BytesIO(raw))
        status('verifying')
        with (regular_reader(tmp) if lite else tmp.open('rb')) as f:
            read_archive(f)
            same_sd(identity)
            os.fsync(f.fileno())
        if lite:
            status('rotating')
            rotate_lite(folder, tmp, identity)
            return
        latest = safe_target(folder, 'latest.tar.gz')
        previous = safe_target(folder, 'previous.tar.gz')
        # Copy the old latest first: a failed rotation still leaves it usable.
        if latest.is_file():
            oldtmp = folder / 'previous.tmp'
            safe_target(folder, 'previous.tmp')
            shutil.copyfile(latest, oldtmp)
            with oldtmp.open('rb') as f:
                os.fsync(f.fileno())
            os.replace(oldtmp, previous)
        os.replace(tmp, latest)
        os.sync()
    finally:
        if is_lite():
            same_sd(identity)
        tmp.unlink(missing_ok=True)


def lite_card_binding(identity):
    # Disk sequence and mount ID legitimately change across reboot. Keep
    # a salted-context hash of the stable CID in the private pending journal.
    cid = identity['cid']
    if not cid or len(cid) > 64:
        raise RuntimeError('The boot SD card identity is unavailable.')
    return hashlib.sha256(('banana-duolite-settings-restore:' + cid).encode()).hexdigest().encode()


def pending_dir():
    return DATA / '.banana-settings-restore'


def stage_restore(identity):
    pending = pending_dir()
    if os.path.lexists(pending):
        raise RuntimeError('A restore is already waiting. Restart to apply it first.')
    stage = DATA / ('.banana-settings-stage-' + uuid.uuid4().hex)
    try:
        stage.mkdir()
        status('verifying')
        archive = safe_target(backup_dir(), 'latest.tar.gz')
        if is_lite():
            with regular_reader(archive) as source:
                m = read_archive(source, stage / 'files')
        else:
            m = read_archive(archive, stage / 'files')
        for name in m['files']:
            safe_target(DATA, name)
        same_sd(identity)
        atomic(stage / 'manifest.json', json.dumps(m).encode())
        atomic(stage / 'phase', b'prepared')
        if is_lite():
            atomic(stage / 'boot-sd', lite_card_binding(identity))
        status('staging')
        flush_data()
        same_sd(identity)
        os.replace(stage, pending)
        flush_data()
    finally:
        if is_lite():
            same_sd(identity)
        if stage.is_dir() and not stage.is_symlink():
            shutil.rmtree(stage)


def copy_atomic(source, target):
    target.parent.mkdir(parents=True, exist_ok=True)
    tmp = target.with_name('.banana-restore-new-' + uuid.uuid4().hex)
    if tmp.is_symlink():
        raise RuntimeError('Unsafe restore temporary path.')
    try:
        with (regular_reader(source) if is_lite() else source.open('rb')) as src, tmp.open('xb') as dst:
            shutil.copyfileobj(src, dst, 1024 * 1024)
            dst.flush(); os.fsync(dst.fileno())
        os.replace(tmp, target)
    finally:
        tmp.unlink(missing_ok=True)


def apply_pending():
    lite = is_lite()
    if lite:
        identity = sd_identity(verify_profile=True)
    else:
        identity = None
    def guard():
        if lite:
            same_sd(identity)
    # A completed transaction is renamed before cleanup. A power cut during
    # deletion cannot turn a successfully applied restore into a broken journal.
    guard()
    if not lite:
        for old in DATA.glob('.banana-settings-finished-*'):
            if old.is_dir() and not old.is_symlink():
                shutil.rmtree(old)
    p = pending_dir()
    if not os.path.lexists(p):
        return
    safe_target(DATA, p.name)
    if lite:
        with regular_reader(safe_target(p, 'boot-sd')) as card:
            if card.read(65) != lite_card_binding(identity):
                raise RuntimeError('The staged restore belongs to a different boot SD.')
    m = json.loads(safe_target(p, 'manifest.json').read_text())
    safe_target(p, 'phase')
    safe_target(p, 'undo.json')
    files = validate_manifest(m)
    for name, item in files.items():
        source = safe_target(p / 'files', name)
        safe_target(DATA, name)
        if lite and not stat.S_ISREG(source.lstat().st_mode):
            raise RuntimeError('Staged restore verification failed. Restore was stopped.')
        if source.stat().st_size != item['size'] or digest(source) != item['sha256']:
            raise RuntimeError('Staged restore verification failed. Restore was stopped.')
    phase = (p / 'phase').read_text()
    if phase == 'prepared':
        undo = {}
        for name in files:
            guard()
            dst = safe_target(DATA, name)
            if dst.exists() and not dst.is_file():
                raise RuntimeError('A restore destination is not a file.')
            undo[name] = dst.exists()
            if undo[name]:
                copy_atomic(dst, safe_target(p / 'undo', name))
        atomic(p / 'undo.json', json.dumps(undo).encode())
        flush_data()
        atomic(p / 'phase', b'applying')
        flush_data()
    elif phase not in ('applying', 'rolling-back'):
        raise RuntimeError('Unknown restore journal state.')
    undo = json.loads((p / 'undo.json').read_text())
    if set(undo) != set(files) or any(type(v) is not bool for v in undo.values()):
        raise RuntimeError('Invalid restore rollback journal.')
    try:
        if phase == 'rolling-back':
            raise RuntimeError('Resuming interrupted restore rollback.')
        for name in files:
            guard()
            copy_atomic(safe_target(p / 'files', name), safe_target(DATA, name))
        flush_data()
    except Exception:
        guard()
        atomic(p / 'phase', b'rolling-back'); flush_data()
        for name, existed in undo.items():
            guard()
            dst = safe_target(DATA, name)
            if existed:
                copy_atomic(safe_target(p / 'undo', name), dst)
            else:
                dst.unlink(missing_ok=True)
        flush_data()
        finished = DATA / ('.banana-settings-finished-' + uuid.uuid4().hex)
        os.replace(p, finished); flush_data(); shutil.rmtree(finished)
        raise RuntimeError('Restore failed. Previous settings were restored.')
    finished = DATA / ('.banana-settings-finished-' + uuid.uuid4().hex)
    os.replace(p, finished); flush_data(); shutil.rmtree(finished)
    atomic(DATA / 'banana/settings-restore-result.txt', b'Settings and user themes restored successfully.\n')
    flush_data()


def main(args):
    RUN.mkdir(parents=True, exist_ok=True)
    with (RUN / 'update-apply.lock').open('a') as update, (RUN / 'sd-media.lock').open('a') as media:
        fcntl.flock(update, fcntl.LOCK_EX | fcntl.LOCK_NB)
        fcntl.flock(media, fcntl.LOCK_EX | fcntl.LOCK_NB)
        if args == ['apply-pending']:
            if is_lite() and not os.path.lexists(pending_dir()):
                return
            apply_pending(); return
        if len(args) not in (2, 3) or args[1] not in ('backup', 'restore'):
            raise RuntimeError('Invalid settings backup request.')
        action = args[1]
        status('checking')
        identity = sd_identity(verify_profile=True) if is_lite() else sd_identity()
        if args[0] == 'probe' and len(args) == 2:
            info = 'Settings and user themes'
            if action == 'restore':
                archive = safe_target(backup_dir(), 'latest.tar.gz')
                if is_lite():
                    with regular_reader(archive):
                        pass  # Check identity/format only when the user consents to verify the contents.
                    info = 'The backup will be verified before staging.'
                else:
                    m = read_archive(archive)
                    info = m['created'] + ' / ' + m['version']
            token = uuid.uuid4().hex
            atomic(RUN / 'userdata-plan.json', json.dumps(dict(action=action, identity=identity, token=token)).encode())
            atomic(RUN / 'userdata-token', (token + '\n').encode())
            status('ready ' + info)
            return
        if args[0] != 'run' or len(args) != 3:
            raise RuntimeError('Explicit confirmation is required.')
        plan = json.loads((RUN / 'userdata-plan.json').read_text())
        if plan != dict(action=action, identity=identity, token=args[2]):
            raise RuntimeError('Backup confirmation expired. Check the SD again.')
        (RUN / 'userdata-plan.json').unlink()
        (RUN / 'userdata-token').unlink(missing_ok=True)
        status('checking')
        atomic(RUN / 'awake.pid', str(os.getpid()).encode())
        try:
            if action == 'backup':
                make_backup(identity)
            else:
                stage_restore(identity)
            status('done ' + action)
        finally:
            (RUN / 'awake.pid').unlink(missing_ok=True)


if __name__ == '__main__':
    try:
        main(sys.argv[1:])
    except BlockingIOError:
        # Do not replace another active operation's status.
        print('Another storage operation is busy.', file=sys.stderr)
        if not (RUN / 'userdata-status').exists():
            status('failed: Another storage operation is busy. Try again shortly.')
        sys.exit(1)
    except Exception as e:
        if sys.argv[1:] == ['apply-pending']:
            if is_lite():
                try:
                    sd_identity(verify_profile=True)
                except Exception:
                    print(str(e), file=sys.stderr)
                    sys.exit(1)
            atomic(DATA / 'banana/settings-restore-result.txt', ('Restore failed: ' + str(e) + '\n').encode())
        else:
            status('failed: ' + str(e))
        print(str(e), file=sys.stderr)
        sys.exit(1)
