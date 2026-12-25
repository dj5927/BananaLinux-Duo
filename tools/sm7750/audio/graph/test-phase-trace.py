import json
from pathlib import Path
import tempfile
import unittest
from phase_trace import trace


class Phases(unittest.TestCase):
    def test_final_scan_and_order(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            with trace(root) as mark:
                mark('launch')
                (root/'retroarch.log').write_bytes(
                    b'[Core] Loading dynamic core\n[Audio] Set audio input rate\n'
                    b'[ALSA] Initialized PLAYBACK\n[Core] Unloading game\n')
                (root/'pipewire.log').write_bytes(b'graph xrun\ngraph xrun\n')
            rows = json.loads((root/'phases.json').read_text())
            self.assertEqual(sorted(rows, key=lambda x: x[0]),rows)
            names = [name for _,name in rows]
            self.assertEqual(names.count('graph xrun'),2)
            self.assertEqual([n for n in names if n!='graph xrun'],
                             ['launch','core load','audio setup','game PCM ready','game unloading'])

    def test_off(self):
        with tempfile.TemporaryDirectory() as tmp:
            with trace(Path(tmp),False) as mark:
                mark('launch')
            self.assertEqual(list(Path(tmp).iterdir()),[])


if __name__=='__main__':
    unittest.main()
