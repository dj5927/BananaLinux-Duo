"""Interrupt only the local QEMU graph started by graph.py, during verified stereo output."""
import time,struct,subprocess as sp
def interrupt(game,env,folder,pcm,bits,processes,restart):
    if len(processes)!=2 or not all(p.poll() is None for p in processes):
        raise RuntimeError("missing isolated test servers")
    pos=0
    deadline=time.monotonic()+5
    word=bits//8
    fmt='<hh' if bits==16 else '<ii'
    with (folder/'game.log').open('wb') as log:
        app=sp.Popen(game,env=env,stdout=log,stderr=log)
        try:
            with pcm.open('rb') as f:
                f.seek(pos)
                while time.monotonic()<deadline:
                    raw=f.read(16384)
                    if len(raw)%(word*2):raise ValueError('unaligned capture')
                    if any(abs((a>>(bits-16))-6000)<=4 and abs((b>>(bits-16))+3000)<=4
                           for a,b in struct.iter_unpack(fmt,raw)):break
                    if not raw and app.poll() is not None:raise RuntimeError('game ended before injection')
                    time.sleep(.002)
                else:raise TimeoutError('no stereo marker')
            if app.poll() is not None:raise RuntimeError("client already exited")
            start=time.monotonic()
            processes[0].terminate()
            processes[0].wait(timeout=4)
            status=app.wait(timeout=5)
            print('disconnected SDL3 fixture exit',status,'elapsed ms',round((time.monotonic()-start)*1000))
            if status!=0:raise RuntimeError("callback stalled after disconnect")
            errors=(folder/"game.log").read_bytes()
            print("game log lines",len(errors.splitlines()),errors[:160])
            if len(errors.splitlines())>100 or b"underrun" not in errors:
                raise RuntimeError("missing disconnect or excessive audio retries")
            processes[1].terminate()
            processes[1].wait(timeout=4)
            processes.clear()
            pcm.rename(folder/'before.raw')
            for name in ("pipewire.log","wireplumber.log","wpctl.log"):
                if (folder/name).exists():(folder/name).rename(folder/("before-"+name))
            restart()
        finally:
            if app.poll() is None:app.kill();app.wait()
