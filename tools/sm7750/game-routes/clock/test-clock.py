"""Exercise ARM RetroArch with a synthetic no-content core, never a real DRM device."""
import os
from pathlib import Path
import subprocess
import sys
import tempfile

here = Path(__file__).resolve().parent
target, staged = [Path(s).resolve() for s in sys.argv[1:]]
muted = '/usr/share/banana/sm7750/muted-alsa.conf'
source = (staged/'usr/libexec/banana/run-retroarch').read_text()
fragment = source[source.index('    # The private null PCM'):source.index('    export BANANA_SM7750_LEASE_MODE=1')]
with tempfile.TemporaryDirectory() as work:
    tmp = Path(work)
    append = tmp/'clock.cfg'
    for name in ['', muted+'.old', '/run/banana/asound.conf', muted]:
        append.write_text('# test\n')
        subprocess.run(['sh','-ec',fragment],env=dict(os.environ,DUOCFG=str(append),ALSA_CONFIG_PATH=name),check=True)
        expected = '# test\n'
        if name == muted:
            expected += 'audio_enable = "false"\nvrr_runloop_enable = "true"\n'
        if append.read_text() != expected:
            raise RuntimeError('unexpected append')
    for rate in [60,50]:
        so = tmp/'clock_libretro.so'
        subprocess.run([os.environ.get('CC','aarch64-linux-gcc'),'-Wall','-Werror','-O2','-fPIC','-shared',
                        f'-DRATE={rate}',here/'clock.c','-o',so],check=True)
        for enabled,vsync in [(False,'false'),(True,'false'),(True,'true')]:
            config = tmp/'base.cfg'
            config.write_text(f'''video_driver = "null"
video_vsync = "{vsync}"
input_driver = "null"
input_joypad_driver = "null"
audio_enable = "true"
audio_driver = "alsa"
audio_device = "default"
audio_latency = "64"
audio_sync = "true"
config_save_on_exit = "false"
video_refresh_rate = "60.0"
vrr_runloop_enable = "false"
''')
            args = ['qemu-aarch64','-L',target,target/'usr/bin/retroarch','-v','--config',config,
                    '-L',so,f'--max-frames={rate*3+2}']
            if enabled:
                args += ['--appendconfig',append]
            result = subprocess.run(args,env=dict(os.environ,HOME=work,XDG_CONFIG_HOME=work,
                                    ALSA_CONFIG_PATH=str(target/muted[1:])),cwd=work,
                                    capture_output=True,text=True,timeout=12,check=True)
            samples = {int(line.split()[1]):float(line.split()[2]) for line in result.stderr.splitlines()
                       if line.startswith('CLOCK ')}
            periods = [samples[i*rate]-samples[(i-1)*rate] for i in range(1,4)]
            print(rate,enabled,vsync,periods,flush=True)
            if ('Initialized PLAYBACK' in result.stderr) == enabled:
                raise RuntimeError('unexpected ALSA playback state')
            if enabled and any(abs(dt-1)>0.08 for dt in periods):
                raise RuntimeError('clock drift')
print('PASS headless core timing')
