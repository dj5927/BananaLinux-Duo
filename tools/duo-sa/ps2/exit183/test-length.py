"""Exercise the emitted replay transformation on disposable small, padded roots."""
from pathlib import Path
import tempfile,hashlib,subprocess as sp,sys
here=Path(__file__).resolve().parent
ref=here.parents[2]/'sm7750/slot-view/replay180'
def sha(data):return hashlib.sha256(data).hexdigest()
for size in (16384,131072,262144):
    with tempfile.TemporaryDirectory(dir='/dev/shm') as directory:
        d=Path(directory)
        for folder in ['sm182','sm183','replay']:(d/folder).mkdir()
        old=b'b'*32768
        data=b'x'*(size-1)+b'\0'
        (d/'sm182/B.sqfs').write_bytes(old)
        (d/'sm183/A.sqfs').write_bytes(data)
        code=(ref/'stage.py').read_text().replace('0ae38a4933e4a88b91438d77184bff442e4bd78eb540147fb9444035011d3d9c',sha(old))
        (d/'replay/stage.py').write_text(code)
        source=(here/'receipts.py').read_text()
        section=source[source.index('s=(here.parent/'):source.index("(here/'replay.sh').write_text")]
        env=dict(here=here,esp='a'*64,new=sha(data),receipt={'A':[size,sha(data)]},re=__import__('re'),Path=lambda path:d/path)
        exec(section,env)
        script=env['s']
        patch=script[script.index('sed -i'):script.index('cat >"$tmp/replay/pins.sha256"')]
        sp.run(['bash','-ec','tmp=$1;here=$2\n'+patch,'bash',directory,here],check=True)
        sp.run([sys.executable,'-B','replay/stage.py',directory],cwd=d,check=True)
        assert (d/'B.sqfs').read_bytes()==data
