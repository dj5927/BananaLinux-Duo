"""Exercise the installed PS2 settings merge in isolation with synthetic data."""
import ast,hashlib,itertools,subprocess,sys,tempfile,textwrap
from pathlib import Path
rows=[s.split('\t') for s in Path(sys.argv[1]).read_text().splitlines()]
keys=[r[0] for r in rows]
assert keys==['ps2_resolution','ee_cycle_rate','ee_cycle_skip','turbo_speed']
fields=['RESOLUTION','EE_RATE','EE_SKIP','TURBO']
game='PS2/테스트 게임.iso'
prefix=game.encode().hex()+'.'
for disk,folder,launcher,pin in [
    ('/mnt/g/Duo-Front-raw-cache18/root-Flip152.squashfs','','run-owner-armsx2','98cd3b85f797168195bacb1e260e70a5f9cff165586e78ebb07365afd1ddb3f0'),
    ('sm155/A.sqfs','sm7750/ps2/','supervisor.py','d4fbfd37f631903e41e64a3bc1b5544566ecc118b986b4c8794efaa4c4791e18')]:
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
    merge=compile(textwrap.dedent(code.split('    opts=choices(',1)[1].split('\n',1)[1].split('    output,N=',1)[0]),launcher,'exec')
    scope={}
    exec(source('lite_profile.py'),scope)
    with tempfile.TemporaryDirectory() as d:
        data=Path(d)
        def lines(pre,vals):
            return ''.join(pre+k+'='+v+'\n' for k,v in zip(keys,vals))
        (data/'emulator-defaults.conf').write_text(lines('ps2.',[r[-1] for r in rows]))
        count=0
        for values in itertools.product(*(r[2:] for r in rows)):
            (data/'rpg-per-game.conf').write_text(lines(prefix,values))
            opts=scope['choices'](data,game,'ps2')
            profile=dict.fromkeys(names,'auto')
            exec(merge,dict(opts=opts,profile=profile,ROWS=table))
            assert profile==dict(zip(names,values))
            assert scope['choices'](data,game+'2','ps2')==dict(zip(keys,[r[-1] for r in rows]))
            count+=1
        assert count==144
        print('PASS',disk,count,'PS2 combinations, Korean labels and adjacent game isolation')
