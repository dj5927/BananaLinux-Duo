"""Patch the Lite image overlay only. Keep the shared RGDS files untouched."""
import hashlib
from pathlib import Path
import sys
root=Path(sys.argv[1])
base=root/'usr/libexec/banana'
wifi,clock,shutdown=base/'wifi',base/'duolite-clock',root/'etc/init.d/rcK'
for path,pin in [
    (wifi,'bc971dc75688a75ebb489853f76158ec78babfcf226d804119f553845550f481'),
    (clock,'0a467f98fe86561ac3aecc7b91acd0a4b7bff9e25d5d0d8f37215a9814a4395d'),
    (shutdown,'6ba9f26ec2efaaf72a6b6d0064adab61258c297b7fef458fb9f515b0ec1175fe')]:
    if hashlib.sha256(path.read_bytes()).hexdigest()!=pin:
        raise ValueError(str(path))
old='hwclock -w 2>/dev/null'
new='/usr/libexec/banana/duolite-clock save || logger -t duolite-clock "SD time save failed"'
assert wifi.read_text().count(old)==2 and shutdown.read_text().count(old)==1
wifi.write_text(wifi.read_text().replace(old,new))
shutdown.write_text(shutdown.read_text().replace(old,
    'if [ -s /run/banana/time-synced ]; then\n    '+new+'\nfi'))
clock.write_bytes(Path(__file__).with_name('duolite-clock').read_bytes())
