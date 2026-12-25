from pathlib import Path
import sys, tempfile, subprocess, runpy
root=Path(sys.argv[1]).resolve()
b=root/'usr/libexec/banana'
sys.path.insert(0,str(b))
adapter=runpy.run_path(str(b/'saturn-supervisor.py'))
with tempfile.TemporaryDirectory() as tmp:
    data=Path(tmp)
    (data/'banana').mkdir()
    key='saturn/테스트 게임.iso'
    other='saturn/옆 게임.iso'
    for i, (resolution,skip,compute) in enumerate([(3,1,0),(2,0,1),(1,1,1)]):
        fields={'resolution':resolution,'frameskip':'on' if skip else 'off','compute':'on' if compute else 'off'}
        (data/'banana/rpg-per-game.conf').write_text(''.join(f"{key.encode().hex()}.{k} = {v}\n" for k,v in fields.items()))
        for name,want in [(key,f'{resolution} {skip} {compute}'),(other,'3 0 1')]:
            work=data/f'work-{i}-{name==key}'
            env,args=adapter['prepare'](data,work,data/'roms'/name,name,True,profile_data=data)
            got=subprocess.check_output(['qemu-aarch64','-cpu','cortex-a53','-L',str(root),'./profile-arm'],env=env,text=True).strip()
            assert got==want,(got,want)
            print('PASS',i,'per-game' if name==key else 'isolated',got)
