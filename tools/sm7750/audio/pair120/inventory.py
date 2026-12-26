"""Private SM7750 input and installed payload comparison, no hardware access."""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from audit import audit, digest, require


def receipt(base, name, expected):
    require(digest(base, name) == expected, name)
    data = json.loads((base / name).read_bytes())
    require(data['firmware_admitted'] is False, 're-review changed input policy')
    return data


def sources(canonical, armada):
    built = receipt(canonical, 'canonical-subset-receipt.json',
                    '53ae5e1b90e54a7f4fb94e3a96f3ebd2522b60f7357a41e95961ffb14ecf2f11')
    acquired = receipt(armada, 'official-armada-acquisition-receipt.json',
                       'bfec26be6483da141deef50b4ec66d0cd83d76ddbcf6800b7bdbb81418ad1244')
    require(acquired['redistribution_allowed'] is False, 're-review source terms')
    return [(canonical, built['verified']), (armada, acquired['files'])]


def compare(files, inputs):
    counts = [0, 0]
    for name, expected in files.items():
        matches = [i for i, (_, records) in enumerate(inputs) if name in records]
        require(len(matches) == 1, 'ambiguous or absent input: ' + name)
        i = matches[0]
        base, records = inputs[i]
        require(records[name]['sha256'] == expected == digest(base/'firmware', name), name)
        counts[i] += 1
    require(counts == [1, 18], 'unexpected source counts')
    return counts


def check(root, inputs):
    shared = root/'usr/share/banana/sm7750'
    require(digest(shared, 'muted-alsa.conf') ==
            '5318f0362c29de651d197bce839a47efb393cf06b29e2a837040898498ad7d58', 'mute fixture')
    session = root/'usr/libexec/banana/sm7750/beta3-owner-test-session.py'
    require('env["ALSA_CONFIG_PATH"]=str(muted)' in session.read_text(), 'review playback policy')
    result = {}
    for model in ('retroid-duo', 'retroid-duo-lite-plus'):
        row = audit(root, model)
        require(row['active_features'] == ['gpu'], 'unexpected preloads')
        built, acquired = compare(row['firmware'], inputs)
        print(model, 'topology', built, 'private Armada', acquired, 'module files',
              len(row['modules']), 'GPU only, muted', flush=True)
        result[model] = row
    return result


if __name__ == '__main__':
    a, b, canonical, armada = (Path(p).resolve(strict=True) for p in sys.argv[1:])
    require(a != b and not (a/'usr/bin/banana-ui').samefile(b/'usr/bin/banana-ui'),
            'need independent mounts')
    inputs = sources(canonical, armada)
    require(check(a, inputs) == check(b, inputs), 'different slot dependencies')
    print('PASS independent source comparison, no admission or physical qualification')
