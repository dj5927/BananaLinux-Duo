"""Exercise refusal before writes on a disposable lab skeleton."""
import importlib.util
from pathlib import Path
import shutil,sys,tempfile

spec=importlib.util.spec_from_file_location('eliza',Path(__file__).with_name('stage-eliza.py'))
module=importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)
with tempfile.TemporaryDirectory() as tmp:
    root=Path(tmp)/'root'
    donor=Path(tmp)/'donor'
    shared=Path('usr/share/banana/sm7750')
    for name in ('retroid-duo','retroid-duo-lite-plus'):
        (root/shared/'shared-profiles'/name).mkdir(parents=True)
    shutil.copyfile(Path(sys.argv[1])/shared/'muted-alsa.conf',root/shared/'muted-alsa.conf')
    ucm=Path('usr/share/alsa/ucm2')
    (root/ucm/'lib').mkdir(parents=True)
    for f in ['lib/card-init.conf','lib/ctl-remap.conf','ucm.conf']:
        (root/ucm/f).touch()
    shutil.copytree(sys.argv[2],donor,symlinks=True)
    def refuse():
        try:module.stage(root,donor)
        except ValueError:return
        raise AssertionError('accepted bad input')
    hifi=donor/'system_files'/ucm/'RetroidPocket/ELIZA/HiFi.conf'
    data=hifi.read_bytes()
    hifi.write_bytes(data+b'  ')
    refuse()
    hifi.write_bytes(data)
    plus=root/shared/'shared-profiles/retroid-duo-lite-plus'
    plus.rmdir()
    refuse()
    plus.mkdir()
    (root/ucm/'RetroidPocket').symlink_to(tmp)
    refuse()
    (root/ucm/'RetroidPocket').unlink()
    assert not (root/ucm/'conf.d').exists()
    module.stage(root,donor)
    refuse()
    assert (root/ucm/'RetroidPocket/ELIZA/HiFi.conf').read_bytes()==data
    print('PASS corrupted donor, missing Plus, linked destination, duplicate stage')
