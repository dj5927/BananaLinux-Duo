from pathlib import Path
import runpy
import tempfile

mod = runpy.run_path(str(Path(__file__).with_name('ra-exit.py')))
start = b'run-retroarch: Duo exit phase=child-reaped uptime_s=91.99 status=0\n'
begin = start.replace(b'child-reaped', b'sync-begin').replace(b'91.99', b'92.01')
end = start.replace(b'child-reaped', b'sync-done').replace(b'91.99', b'92.22')
sample = start + b'private\n[ALSA] Duo audio drop_ms=2 close_ms=15\n' + begin + end
with tempfile.TemporaryDirectory() as tmp:
    log = Path(tmp)/'game.log'
    for prefix in (b'', b'x'*200000+b'\n', b'x'*(65535-len(sample))+b'\n'):
        log.write_bytes(prefix+sample)
        assert mod['summarize'](mod['recent'](log)) == dict(
            status=0, cleanup_before_sync_ms=20, sync_ms=210, resolution_ms=10,
            audio=[dict(drop_ms=2, close_ms=15)])
    for bad in (sample[:-1], sample+start, start+end, start+begin+begin+end,
                start+begin+end.replace(b'=0', b'=1'), start+begin+end.replace(b'92.', b'91.'),
                start+b'x'*70000+b'\n'+begin+end, start+begin+b'private\n'):
        log.write_bytes(bad)
        try:
            mod['summarize'](mod['recent'](log))
        except ValueError:
            continue
        raise AssertionError('accepted incomplete exit')
    link = Path(tmp)/'link'
    link.symlink_to(log)
    try:
        mod['recent'](link)
    except OSError:
        pass
    else:
        raise AssertionError('followed link')
print('PASS bounded numeric exit report, phase order, incomplete records and link refusal')
