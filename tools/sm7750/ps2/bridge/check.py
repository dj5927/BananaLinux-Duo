import runpy,sys,os
from pathlib import Path
root=Path(sys.argv[1]).resolve()
lib=root/'usr/libexec/banana/sm7750/ps2'
sys.path.insert(0,str(lib))
import armsx2_owner_profile,lite_profile
s=runpy.run_path(str(lib/'supervisor.py'))
f=s['verify']
f.__globals__['R']=root/'usr/lib/banana/sm7750-ps2-test'
f.__globals__['ARM']=f.__globals__['R']/'armsx2'
f()
for w,h in ((640,360),(960,540)):
    size=f'{w}x{h}'
    assert s['output_geometry']({'ps2_output':size})==(size,64+w*h*4)
print('PASS staged PS2 manifest, modules, geometry')
