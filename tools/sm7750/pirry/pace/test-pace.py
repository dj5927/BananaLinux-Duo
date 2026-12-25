"""Exercise the actual private supervisor's driver selection and packaged SDL."""
import ast
from pathlib import Path
import subprocess
import sys

root=Path(sys.argv[1]).resolve()
base=root/'usr/libexec/banana/sm7750'
src=(base/'pirry/supervisor.py').read_text()
muted='/usr/share/banana/sm7750/muted-alsa.conf'
assert muted in (base/'beta3-owner-test-session.py').read_text()
calls=[call for call in ast.walk(ast.parse(src)) if isinstance(call,ast.Call) and
       any(k.arg=='BANANA_SATURN_CONTROL_ACK' for k in call.keywords)]
call,=calls
expr,=[k.value for k in call.keywords if k.arg=='SDL_AUDIODRIVER']
def driver(path):
    env={} if path is None else {'ALSA_CONFIG_PATH':path}
    return eval(compile(ast.Expression(expr),'supervisor.py','eval'),
                {'__builtins__':{}}, {'env':env})

for path in (None,'',muted+'.bak','/usr/share/banana/front-audio/client.conf','/etc/asound.conf'):
    assert driver(path)=='alsa'
assert driver(muted)=='dummy'
print('PASS private mute only, five other routes retain ALSA',flush=True)
for _ in range(3):
    subprocess.run(['bash','run.sh',root,driver(muted)],check=True)
