"""Run the installed 181 writer alone, with a temporary file as B."""
import ast,hashlib,sys,tempfile,subprocess
from pathlib import Path
here=Path(__file__).resolve().parent
def need(ok,msg):
    if not ok:raise ValueError(msg)
tree=ast.parse((here.parent/'pair124/replay.py').read_text())
tree.body=[x for x in tree.body if isinstance(x,ast.FunctionDef) and x.name=='write_slot']
assert len(tree.body)==1
exec(compile(tree,'write_slot','exec'))
image=Path('/mnt/g/Duo-Front-raw-cache18/root-Writer181.squashfs')
with image.open('rb') as f:
    digest=hashlib.file_digest(f,'sha256').hexdigest()
with tempfile.TemporaryDirectory(dir='/dev/shm') as tmp:
    stage=Path(tmp)/'input'
    stage.mkdir()
    (stage/'rootfs.squashfs').symlink_to(image)
    write_slot(Path(sys.argv[1]),stage,dict(bytes=image.stat().st_size,sha256=digest))
