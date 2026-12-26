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
    ui.write_bytes(b'menu-audio first-cue config_ms=1 open_ms=210 setup_ms=221 rc=0\n'
        b'menu-audio route-not-ready timeout_ms=1500\nmenu-audio prime-retry idle-stall\n'
        b'menu-audio write-stall_ms=181 rc=-11 remaining_frames=64 route=secret\n'
        b'menu-audio drop_ms=2 hw_free_ms=25 close_ms=5 drop_rc=0 free_rc=-5 close_rc=0\n'
        b'duo-latency event=guest-fork request_to_fork_ms=300\n'
        b'duo-latency event=launch-phases perf_nas_ms=88 request_to_fork_ms=300\n'
        b'duo-latency event=return-phases stats_sync_ms=103.34 display_open_ms=17.6\n'
        b'duo-latency event=return-raster-ready compose_ms=8.1\n'
        b'duo-latency event=return-fresh-pageflips compose_ms=12.3\n')
    data=report(base)
    assert 'secret' not in json.dumps(data)
    assert data['events']==dict(audio_route_timeout=1,audio_prime_retry=1,audio_write_stall=1,
                                audio_write_error=1,audio_close_error=1)
    for field, value in [('audio.first-cue.open_ms',210),('audio.write-stall_ms',181),
                         ('audio.hw_free_ms',25),('display.request_to_fork_ms',300),
                         ('display.perf_nas_ms',88),('display.stats_sync_ms',103.34),
                         ('display.compose_ms',8.1),('display.present.compose_ms',12.3)]:
        assert data['timing'][field]['n']==1 and data['timing'][field]['first']==value
    ui.write_bytes(b'duo-latency event=launch-phases request_to_fork_ms=170.1\n')
    assert report(base)['timing']['display.request_to_fork_ms']['first']==170.1
    ui.unlink()
    ui.symlink_to(base/'owner-armsx2.log')
    try:report(base)
    except OSError:pass
    else:raise AssertionError('followed symlink')
print('PASS numeric report, partial lines, missing trace, two PS2 runs and link rejection')

with tempfile.TemporaryDirectory() as td:
    base=Path(td)
    req=b'Owner ARMSX2 control 1 pause 1 menu_token=12345\n'
    ack=b'Owner ARMSX2 result 1 pause pause_ok menu_token=12345\n'
    resume=b'Owner ARMSX2 control 3 resume 1 menu_token=12346\n'
    reply=b'Owner ARMSX2 result 3 resume resume_ok menu_token=12346\n'
    (base/'owner-armsx2.log').write_bytes(
        header+req+ack+resume+reply+
        header+req+ack+resume+reply.replace(b'12346',b'12347')+
        header+req+ack+resume+reply.replace(b'12346',b'12345')+
        header+reply+req+ack+b'PS2: native game settings not saved during shutdown\n'+
        header+req+ack.replace(b'pause_ok',b'blocked')+resume+reply)
    data=report(base)
    assert '1234' not in json.dumps(data)
    assert [r['menu'] for r in data['ps2']]==[
        {'paired_resume':1},
        {'paired_resume':1,'resume_retargeted':1},
        {'unmatched_reply':1,'missing_reply':1,'paused_at_log_end':1},
        {'unmatched_reply':1,'ini_errors':1,'paused_at_log_end':1},
        {'not_accepted':1,'unpaired_resume':1}]
print('PASS paired pause/resume, retarget, stale ACK, run reset, blocked pause and INI error')
