"""Use independent Lab121 slot pins with the Lab120 carrier reader."""
from pathlib import Path
import runpy
import sys

reader = Path(__file__).resolve().parents[3]/'sm7750/audio/pair120/read-image.py'
verify = runpy.run_path(str(reader))['verify']
pins = (
    ('A', 436764672, 'b805e266f93c11dc832efb3c09c05be26f6aa2a1c1fc26d9dfffd48f1ea9b258'),
    ('B', 436764672, '2ed24b7d961fb472a2e6162646dfc3aa4ad42c16a951ef68d6c0fe53a5ff2a7a'),
)
verify(Path(sys.argv[1]), pins)
print('PASS Lab121 compressed A121/B118 identities, padding and gzip CRC')
