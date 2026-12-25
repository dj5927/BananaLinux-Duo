"""Check temporary pad and save preparation without any game data."""
from pathlib import Path
import runpy
import sys
import tempfile
import xml.etree.ElementTree as ET

root=Path(sys.argv[1]).resolve()
tools=root/'usr/libexec/banana/sm7750/pirry'
sys.path.insert(0,str(tools))
supervisor=runpy.run_path(str(tools/'supervisor.py'))
base=supervisor['original_supervisor']()
assert not (root/'etc/banana/sm7750-pirry-owner-test').exists()
with tempfile.TemporaryDirectory() as tmp:
    work=Path(tmp)
    data=work/'data'
    data.mkdir()
    run=work/'run'
    run.mkdir()
    rom=work/'Fixture.iso'
    env,args=base.prepare(data,run,rom,"saturn/Fixture.iso",True,profile_data=data)
    cfg=run/'home/.emulationstation/es_input.cfg'
    before=cfg.read_bytes()
    for bad in ('','x\tpad','0'*32+'\tpad','a'*32+'\tbad\nname'):
        try:supervisor['set_inputs'](run,bad)
        except ValueError:pass
        else:raise AssertionError('invalid pad accepted')
        assert cfg.read_bytes()==before
    for name in ('Duo & Test','한글 패드'):
        supervisor['set_inputs'](run,'a'*32+'\t'+name+'\n')
        node=ET.parse(cfg).getroot().find('inputConfig')
        assert node.get('deviceName')==name and node.get('deviceGUID')=='a'*32
        assert len(node.findall('input'))==14
    assert args[-1]==str(rom) and env['BANANA_SATURN_FPS']==str(run/'fps')
    print('PASS private Saturn profile, pad selection and XML escaping')
