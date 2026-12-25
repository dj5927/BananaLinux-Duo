"""Exercise the extracted Saturn launcher with Korean filenames, without a disc."""
from pathlib import Path
from itertools import product
import json
import runpy
import sys
import tempfile

tools=Path(sys.argv[1]).resolve()
sys.path.insert(0,str(tools))
base=runpy.run_path(str(tools/'saturn-supervisor.py'))
with tempfile.TemporaryDirectory() as tmp:
    root=Path(tmp)
    profile=root/'banana'
    profile.mkdir()
    game='saturn/한글 게임.chd'
    global_values={'resolution':'2','frameskip':'on','compute':'off','interlace':'on'}
    (profile/'emulator-defaults.conf').write_text(''.join(f'saturn.{k} = {v}\n' for k,v in global_values.items()))
    n=0
    for values in product(('3','2','1'),('off','on'),('off','on'),('off','on')):
        own=dict(zip(global_values,values))
        (profile/'rpg-per-game.conf').write_text(''.join(f'{game.encode().hex()}.{k} = {v}\n' for k,v in own.items()))
        for key,expected in [(game,own),('saturn/다른 게임.chd',global_values)]:
            run=root/f'run{n}'
            run.mkdir()
            env,args=base['prepare'](root,run,root/key,key,True,profile_data=root)
            data=json.loads(Path(env['BANANA_SATURN_CONFIG']).read_text())
            assert data['Resolution']==int(expected['resolution'])
            assert data['frame skip'] is (expected['frameskip']=='on')
            assert data['Use compute shader'] is (expected['compute']=='on')
            assert data['interlace half']==int(expected['interlace']=='on')
            assert args[-1]==str(root/key)
            n+=1
    print('PASS',n,'Saturn settings, isolated per-game and global values')
