import json,tempfile
from pathlib import Path
from session import report
from test_capture import header,sample
with tempfile.TemporaryDirectory() as td:
    base=Path(td)
    empty=report(base)
    assert not empty['timing'] and not empty['ps2'] and not empty['display_trace_present']
    ui=base/'banana-ui.log'
    ui.write_bytes(b'private title\nmenu-audio first-cue accepted_ms=18 clock_ms=900\n'
        b'menu-audio prime setup_ms=25 rc=0\nmenu-audio handoff refused: close not acknowledged\n'
        b'PS2 menu handshake failed, recovery=1\nduo-latency event=guest-fork select_to_fork_ms=122.5\n'
        b'duo-latency event=game-return since_exit_ms=13 confirmed=1\n'
        b'duo-latency event=game-return since_exit_ms=255 confirmed=0\n'
        + b'x'*4096+b'menu-audio prime setup_ms=999\nmenu-audio prime setup_ms=999')
    (base/'owner-armsx2.log').write_bytes(header+sample+
        b'Owner ARMSX2 result 2 pause pause_ok menu_token=1\n'+header.replace(b'640x360',b'960x540')+
        sample.replace(b'valid=1',b'valid=0')+b'Owner ARMSX2 timeout 3 resume; no retry\n')
    data=report(base)
    assert 'private' not in json.dumps(data)
    assert data['timing']['audio.accepted_ms']['first']==18
    assert data['timing']['audio.prime.setup_ms']['max']==25
    assert data['timing']['display.since_exit_ms']['n']==1
    assert data['events']==dict(ps2_handshake_fail=1,handoff_refused=1,unconfirmed_return=1)
    first,second=data['ps2']
    assert first['counts']['pause.pause_ok']==1 and first['values']['speed_pct']['max']==98.5
    assert second['output']=='960x540' and 'speed_pct' not in second['values']
    assert second['counts']['resume.timeout']==1
    ui.unlink()
    ui.symlink_to(base/'owner-armsx2.log')
    try:report(base)
    except OSError:pass
    else:raise AssertionError('followed symlink')
print('PASS numeric report, partial lines, missing trace, two PS2 runs and link rejection')
