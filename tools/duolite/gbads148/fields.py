"""Exercise only the numeric field validation, never dispatch an emulator."""
import ast, sys
from pathlib import Path
from types import SimpleNamespace
def parser(path):
    tree=ast.parse(Path(path).read_text())
    main,=[n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name=='main']
    loop,=[n for n in main.body if isinstance(n,ast.For)]
    validator=compile(ast.Module(body=[loop],type_ignores=[]),str(path),'exec')
    def check(env):
        try:exec(validator,{'os':SimpleNamespace(environ=env)})
        except ValueError:return False
        return True
    return check

old,new=map(parser,sys.argv[1:3])
gen='BANANA_GBADS_LOWER_GENERATION'
base={'BANANA_DRM_LEASE_FD':'7','BANANA_GBADS_LOWER_FD':'11',gen:'1'}
assert old(base) and new(base)
for key in base:
    assert not new({k:v for k,v in base.items() if k!=key})
    for val in ['', '0','-1','+1',' 2','2 ','01','１','4294967296','1'*5000]:
        assert not new({**base,key:val})
    for val in ['2147483648','3000000000','4294967295']:
        assert not old({**base,key:val})
        assert new({**base,key:val})==(key==gen)
    assert new({**base,key:'2147483647'})
print('PASS signed descriptor bounds and unsigned generation, missing or invalid fields rejected')
