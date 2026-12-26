from pathlib import Path
import sys
d=Path(sys.argv[1])
def edit(file,changes):
    p=d/file
    s=p.read_text()
    for old,new in changes:
        if old not in s:raise ValueError(old)
        s=s.replace(old,new)
    p.write_text(s)
edit('entry.py',[('sm155','sm169'),('sm146','sm168'),('146 + 155','168 + 169')])
edit('stage.sh',[
('ln -s "$base/sm155/A.sqfs" "$tmp/B.sqfs"', '(cd "$tmp";python3 -B "$replay/stage.py" "$base")'),
('sm155','sm169'),('sm146','sm168'),('Lab146.fat','Lab168.fat'),
('89a74cda8b47a97b8d302b1780e24251ad6e5df60e208debb237b7d30059518e','592c74b44de6a0819307d4596c8cd1b13cf6eb84e90cc0c104de77e30be5ab1a'),
('head -2 "$here/inputs.sha256"','cat "$replay/pins.sha256"')])
# The original fixture promotes only its last synthetic model. Replay
# promotion and rollback separately against two independent FAT files.
edit('count.py',[
    ("disk=Path('copy.fat')","disk=Path(sys.argv[2]+'.fat')"),
    ('    t=Trial(model,old,root,candidate,stable_body,settings)', '''    if model!=sys.argv[2]:continue
    t=Trial(model,old,root,candidate,stable_body,settings)''')])
edit('stage.sh',[('python3 -B "$3/count.py" "$3"', '''for model in retroid-duo retroid-duo-lite-plus;do
    cp --sparse=always copy.fat "$model.fat"
    python3 -B "$3/count.py" "$3" "$model"
    echo "PASS independent rollback $model"
done''')])
