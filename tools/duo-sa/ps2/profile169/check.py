"""Exercise the installed PS2 settings merge in isolation with synthetic data."""
import ast,hashlib,itertools,subprocess,sys,tempfile,textwrap
from pathlib import Path
rows=[s.split('\t') for s in Path(sys.argv[1]).read_text().splitlines()]
keys=[r[0] for r in rows]
assert keys==['ps2_resolution','ee_cycle_rate','ee_cycle_skip','turbo_speed','fast_boot']
fields=['RESOLUTION','EE_RATE','EE_SKIP','TURBO','FAST_BOOT']
game='PS2/테스트 게임.iso'
prefix=game.encode().hex()+'.'
for disk,folder,launcher,pin in [
    ('/mnt/g/Duo-Front-raw-cache18/root-Profile169.squashfs','','run-owner-armsx2','acd8821b569aa47d9ee96f6216efdfe459a8ccb708a12275d130e01d588c1f08'),
    ('sm169/A.sqfs','sm7750/ps2/','supervisor.py','b8c4ac887e367645179d8d856b337c51337f722ba58193552431279c44ea3120')]:
    def read(path):
        return subprocess.check_output(['unsquashfs','-cat',disk,path])
    def source(name):
        return read('usr/libexec/banana/'+folder+name).decode()
    ui=read('usr/bin/banana-ui')
    assert hashlib.sha256(ui).hexdigest()==pin
    for key,label,*values in rows:
        assert key.encode() in ui and label.encode() in ui
    owner=ast.parse(source('armsx2_owner_profile.py'))
    table=ast.literal_eval(next(n.value for n in owner.body if isinstance(n,ast.Assign) and n.targets[0].id=='ROWS'))
    names=['BANANA_OWNER_ARMSX2_'+field for field in fields]
    for name,row in zip(names,rows):
        assert next([c[0] for c in r[5]] for r in table if r[4]==name)==row[2:]
    code=source(launcher)
    assert code.count('    for row in ROWS:')==1 and 'ee.update(profile)' in code
    import os
    class FixtureOS:
        def __init__(self,env):self.environ=env
        def __getattr__(self,key):return getattr(os,key)
    if not __debug__:raise RuntimeError('assertions required')
    engine=read('usr/lib/banana/'+('sm7750-ps2-test' if folder else 'owner-gpu-test')+'/armsx2/armsx2-sdl')
    for row in table:assert row[4].encode()+b'\0' in engine
    assert 'eng=subprocess.Popen([str(ARM/"armsx2-sdl"),"--headless",output,str(rom)],env=ee,' in code
    assert 'present=subprocess.Popen([str(ARM/"armsx2-presenter")],env=pe,' in code
    def block(start,end):
        a=code.index(start)
        return textwrap.dedent(code[a:code.index(end,a)])
    envcode=compile(block('def output_geometry(', 'def need(')+
                    block('    opts=choices(', '    frame=os.memfd_create(')+
                    block('            common={', '            status=Path(')+
                    'ee.update(profile)\n',launcher,'exec')
    with tempfile.TemporaryDirectory() as tmp:
        data=Path(tmp)/'banana'
        data.mkdir()
        scope=dict(DATA=data.parent,ROWS=table,frame=7,d=tmp,R=data,home=data,lease=8,state_dir=data,icd=data)
        exec(source('lite_profile.py'),scope)
        defaults=data/'emulator-defaults.conf'
        pergame=data/'rpg-per-game.conf'
        def lines(pre,values):
            return ''.join(pre+k+'='+v+'\n' for k,v in zip(keys,values))
        home=[r[-1] for r in rows]
        defaults.write_text(lines('ps2.',home))
        base={r[4]:'auto' for r in table}
        base['BANANA_OWNER_ARMSX2_PROFILE_V1']='1'
        base['BANANA_OWNER_ARMSX2_FAST_BOOT']='auto'
        def check(key,values,size):
            env=dict.fromkeys(base,'stale')
            env['BANANA_GAME_KEY']=key
            scope.update(profile=base.copy(),os=FixtureOS(env))
            exec(envcode,scope)
            ee,pe=scope['ee'],scope['pe']
            wanted={**base,**dict(zip(names,values))}
            assert {k:ee[k] for k in base}==wanted
            with open(sys.argv[2],"a") as log:print(*(ee[k] for k in names),file=log)
            assert not set(pe).intersection(base)
            assert ee['BANANA_OWNER_ARMSX2_OUTPUT']==pe['BANANA_OWNER_ARMSX2_OUTPUT']==size
            w,h=map(int,size.split('x'))
            assert scope['N']==64+4*w*h
        count=0
        for size in ('640x360','960x540'):
            for values in itertools.product(*(r[2:] for r in rows)):
                pergame.write_text(lines(prefix,values)+prefix+'ps2_output='+size+'\n')
                check(game,values,size)
                check(game+'2',home,'640x360')
                count+=1
        assert count==864
        print('PASS',disk,count,'profiles and adjacent-game checks, engine environment and presenter isolation')
