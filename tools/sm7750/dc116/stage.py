"""Only modify a fresh overlay whose lower layer is private Lab115 A."""
from pathlib import Path
from hashlib import sha256
import sys, shutil
root=Path(sys.argv[1])
lib=root/'usr/libexec/banana'
dc=lib/'sm7750/dc'
launcher=lib/'run-flycast'
session=lib/'sm7750/beta3-owner-test-session.py'
for path,digest in ((launcher,'957c7a07f9e694772d1d21606bea9faea5a413574c2e5b72fcbc9398de4f0d62'),
    (session,'8accc5c33649e21c6a1792af0b984b7dd5c0cf7694f3e503669c8ab7d8f038c1'),
    (root/'etc/banana/systems.conf','5006e7cb90a9e019ee5cf2596aebf0a55dc3893970b929fef1227e93f08aaf63')):
    if path.is_symlink() or sha256(path.read_bytes()).hexdigest()!=digest:
        raise ValueError(path)
for target in (dc/'guest',dc/'worker.py',root/'etc/banana/update-enabled'):
    if target.is_symlink() or target.exists():raise FileExistsError(target)
s=session.read_text()
pattern="for d in ('dos','c64',"
assert s.count(pattern)==1
s=s.replace(pattern,"for d in ('dreamcast','scummvm','dos','c64',")
shutil.copy2(launcher,dc/'guest')
launcher.unlink()
for target in (launcher,dc/'worker.py'):
    shutil.copyfile(Path(__file__).with_name('worker.py'),target)
    target.chmod(0o755)
session.write_text(s)
