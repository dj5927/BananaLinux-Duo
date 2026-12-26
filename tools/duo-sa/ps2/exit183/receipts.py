"""Prepare local test inputs only after independent readback of both private images."""
from pathlib import Path
import hashlib,json,re
here=Path(__file__).resolve().parent
def digest(p):
    with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
if 'PAIR183-PASS' not in Path('pair183.log').read_text().splitlines():raise ValueError('pair')
receipt=json.loads(Path('sm183/lab-receipt.json').read_bytes())
new=receipt['A'][1]
if new!=digest(Path('sm183/A.sqfs')):raise ValueError('A')
esp=digest(Path('/mnt/g/Duo-Front-raw-cache18/Lab182.fat'))
s=(here.parent/'native182/replay.sh').read_text()
prior='cb83f6c0954b3d1d52174380af26f88a578d49fbf5735c3ed9d2762f1a028b0e'
s=s.replace('/sm182/g','/sm183/g').replace('/sm169/g','/sm182/g').replace('/169 + 182/g','/182 + 183/g').replace('/Lab169/g','/Lab182/g')
s=s.replace('2cea063528a2351ca63d65f075bdd1fc737fe402a09399ce4128287eec34178d',esp).replace(prior,new)
s=re.sub(r'^[a-f0-9]{64}  A.sqfs$',prior+'  A.sqfs',s,flags=re.M)
size=receipt['A'][0]
if size!=Path('sm183/A.sqfs').stat().st_size or size<=8192:raise ValueError('A length')
marker='cat >"$tmp/replay/pins.sha256"'
assert s.count(marker)==1
s=s.replace(marker,f'''sed -i 's/437522432/{size}/g;s/218761216/{size//2}/g;s/437522431/{size-1}/g' "$tmp/replay/stage.py"
'''+marker)
s=s.replace(marker,'python3 -B "$here/extent.py" "$tmp/replay/stage.py"\n'+marker)
(here/'replay.sh').write_text(s)
lines=[]
for label in ['Exit183','SM7750-Lab183']:
    folder=Path('/mnt/g/Duo-Front-'+label+'-PRIVATE-1226')
    for f in ('RAW-SHA256.txt','SHA256SUMS.txt'):
        line=(folder/f).read_text().strip()
        if not re.fullmatch(r'[0-9a-f]{64}  Duo[a-zA-Z0-9-]+\.img(\.gz)?',line):raise ValueError(line)
        lines.append(line)
(here/'images.sha256').write_text('\n'.join(lines)+'\n')
