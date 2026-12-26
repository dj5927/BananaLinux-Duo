"""Check local replay route selection without opening any images."""
from pathlib import Path
import runpy,sys
p=Path(__file__).resolve().parent.parent/'front-ota/pair124/replay.py'
def selected(mode):
    sys.argv=[str(p),'.','.',mode]
    result=runpy.run_path(str(p))
    assert result['previous_version'] in result['images'] and result['target_version'] in result['images']
    return result['previous_version'],result['target_version'],result['swap_client']
assert selected('--installed-145')==(145,147,False)
assert selected('--installed-147')==(147,148,False)
assert selected('--installed-148')==(148,149,False)
assert selected('--installed-149')==(149,150,False)
assert selected('--installed-150')==(150,152,False)
assert selected('--installed-149-to-152')==(149,152,False)
assert selected('--installed-145-to-150')==(145,150,False)
assert selected('--installed-145-to-149')==(145,149,False)
assert selected('--installed-145-to-148')==(145,148,False)
assert selected('--retry-130')==(127,129,True)
for mode in ('--installed-150-to-151','--installed-152-to-150','--installed-150-to-149','--installed-148-to-145','--installed-145-to-145','--installed-145-to-999999','--installed-145-to-146','--installed-127-to-148'):
    try:selected(mode)
    except ValueError:pass
    else:raise AssertionError(mode)
print('PASS previous routes, 145 through 152, unknown target and downgrade rejected')
