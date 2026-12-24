#!/usr/bin/env python3
"""No actual sysfs, mixer or kernel access; exact helper in disposable root."""
import os
from pathlib import Path
import subprocess
import tempfile
import unittest

HELPER=Path(__file__).resolve().parents[2]/'buildroot/board/duolite/rootfs/usr/libexec/banana/duolite-audio-evidence'

class Evidence(unittest.TestCase):
    def test_filtered_output_and_exact_board_gate(self):
        with tempfile.TemporaryDirectory() as temp:
            r=Path(temp)
            for p in ('etc/banana','sys/firmware/devicetree/base','run/banana','bin'):
                (r/p).mkdir(parents=True)
            (r/'etc/banana/board').write_text('duolite\n')
            compatible=r/'sys/firmware/devicetree/base/compatible'
            compatible.write_bytes(b'retroidpocket,duolite\0qcom,sm6125\0')
            route=r/'run/banana/asound.conf'
            route.write_text('pcm.!default { playback.pcm { type bluealsa device "A0:12:34:56:78:90" } }\n')
            tool=r/'tool'
            script=HELPER.read_text()
            for k in ('/etc/banana/','/sys/firmware/','/sys/kernel/','/run/banana/'):
                script=script.replace(k,str(r)+k)
            tool.write_text(script)
            (r/'bin/uname').write_text('#!/bin/sh\necho 7.3.5-banana-duolite\n')
            (r/'bin/dmesg').write_text("""#!/bin/sh
cat <<'LOG'
[100.001] aw88166 1-0034: start update Music
[100.005] aw88166 1-0034: dsp config len:4096
[101.100] aw88166 1-0035: pa stop check fail:0x0020
[101.103] aw88166 1-0035: dsp firmware len:8192
[103.000] q6adm: ADM copp cmd timedout
[103.001] asoc: ASoC: close FE MultiMedia1
[104.000] Other: password=secret 192.168.0.33
[105.000] aw88166 1-0034: value raw-register-value
LOG
""")
            for p in (r/'bin/uname',r/'bin/dmesg'): p.chmod(0o755)
            env=dict(os.environ,PATH=str(r/'bin')+':'+os.environ['PATH'])
            def invoke(*args):
                return subprocess.run(['sh',str(tool),*args],capture_output=True,text=True,env=env)
            ok=invoke()
            self.assertEqual(ok.returncode,0,ok.stderr)
            for marker in ('playback_route=bluetooth','dsp config len:4096','pa stop check fail:0x0020','dsp firmware len:8192','ADM copp cmd timedout','close FE MultiMedia1'):
                self.assertIn(marker,ok.stdout)
            for secret in ('password','192.168','A0:12','raw-register-value'):
                self.assertNotIn(secret,ok.stdout)
            for body,label in (
                ('pcm_type.banana_eq {}\n','speaker-eq'),
                ('pcm.!default { playback.pcm "hw:0,1" }\n','headphones'),
                ('pcm.!default { playback.pcm "hw:0,0" }\n','speaker'),
                ('pcm.!default { playback.pcm "null" }\n','unknown-or-null')):
                route.write_text(body)
                self.assertIn('playback_route='+label,invoke('capture').stdout)
            self.assertEqual(invoke('invalid').returncode,2)
            self.assertEqual(invoke('trace-on').returncode,78) # no disposable debugfs
            compatible.write_bytes(b'retroidpocket,duo\0qcom,eliza\0')
            self.assertEqual(invoke().returncode,78)
            self.assertEqual(invoke('trace-on').returncode,78)

if __name__=='__main__':
    unittest.main()
