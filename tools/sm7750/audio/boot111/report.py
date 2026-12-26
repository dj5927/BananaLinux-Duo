"""SM7750 private session. Only report readiness, never touch a sound stream."""
import json
import os
from pathlib import Path
import runpy
import stat

def classify(root, model):
    plan = runpy.run_path(str(Path(__file__).with_name('playback-plan.py')))
    if model not in plan['PROFILES']:
        raise ValueError('unknown shared profile')
    cfg = root/'usr/share/banana/sm7750/shared-profiles'/model/'preload.json'
    gpu_only = json.loads(cfg.read_bytes())['features'] == ['gpu']
    card = plan['diagnose'](root,model)
    result = dict(schema=1, board=model, stage=card['stage'], gpu_only=gpu_only,
                  playback='muted', jack='not-probed')
    if card['stage'] == 'nodes-matched':
        for key,entry in plan['plan'](root,model).items():
            path = root/'dev/snd'/entry['name']
            result[key] = dict(name=entry['name'], readable=os.access(path,os.R_OK),
                               writable=os.access(path,os.W_OK))
    return result

def store(data, report):
    flags = os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW | os.O_CLOEXEC
    directory = os.open(data, flags)
    try:
        for component in ('banana','logs'):
            child = os.open(component,flags,dir_fd=directory)
            os.close(directory)
            directory = child
        name = 'sm7750-audio-boot.json'
        try:
            existing = os.stat(name,dir_fd=directory,follow_symlinks=False)
        except FileNotFoundError:
            pass
        else:
            if not stat.S_ISREG(existing.st_mode) or existing.st_nlink != 1:
                raise ValueError('unexpected log entry')
        temp = '.audio-'+os.urandom(8).hex()
        fd = os.open(temp,os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW,0o600,dir_fd=directory)
        try:
            with os.fdopen(fd,'w') as stream:
                json.dump(report,stream,sort_keys=True)
                stream.write('\n')
            os.replace(temp,name,src_dir_fd=directory,dst_dir_fd=directory)
        except BaseException:
            os.unlink(temp,dir_fd=directory)
            raise
    finally:
        os.close(directory)

def record(model):
    store(Path('/data'),classify(Path('/'),model))
