"""ARM64 PipeWire/WirePlumber playback test. Only file and null ALSA sinks."""
import argparse,os,subprocess as sp,tempfile,time
from array import array
from wavecheck import compare
from pathlib import Path

def verify(data,frames):
    active=[i for i in range(0,len(data),2) if abs(data[i])>200]
    if len(active)<sum(frames):raise ValueError("short stereo capture")
    start=0
    for ident,n in enumerate(frames,1):
        offset=active[start]
        for j in range(n):
            index=offset+2*j
            sample=3000*ident+(900 if j==0 else 500 if j==n-1 else 0)
            if j//24%2:sample=-sample
            if abs(data[index]-sample)>80 or abs(data[index+1]+sample/2)>80:
                raise ValueError((ident,j,data[index:index+2],sample))
        start+=n
    if start!=len(active):raise ValueError('extra samples')
    print('PASS stereo',start,'frames, first and last markers retained')

def exercise(args,t,bits):
    root=args.root.resolve(strict=True)
    stage=args.stage.resolve(strict=True)
    lib=stage/'usr/lib'
    share=stage/'usr/share'
    if root==Path('/') or stage==Path('/'):raise ValueError('use scratch roots')
    rt=t/'rt'
    rt.mkdir(mode=0o700)
    fmt='S%dLE'%bits
    config=(args.config/'front.conf').read_text()
    if config.count('audio.format = S16LE')!=1:raise ValueError('unexpected base config')
    if args.idle_check:
        timeout='session.suspend-timeout-seconds = '+('180' if args.idle_check=='original' else '0')
        if config.splitlines().count('        '+timeout)!=1 or 'node.always-process' in config:
            raise ValueError('expected dedicated idle107 sink')
        if args.idle_check=='control':
            config=config.replace(timeout,'session.suspend-timeout-seconds = 1')
    if args.continuous:
        marker='node.pause-on-idle = false'
        if config.count(marker)!=1 or 'node.always-process' in config:
            raise ValueError('unexpected idle policy')
        config=config.replace(marker,marker+'\n        node.always-process = true')
    if args.gain:
        from level import muted_config
        config=muted_config(config)
    (t/'sink.conf').write_text(config.replace('audio.format = S16LE','audio.format = '+fmt))
    pcm=t/'output.raw'
    (t/'server.conf').write_text('pcm.!default { type file slave.pcm { type null } file "'+str(pcm)+'" format "raw" }\n')
    (t/'client.conf').write_text('pcm.!default { type pipewire server "banana-front" playback_node "banana-local" }\n')
    env=dict(PATH='/usr/bin:/bin',HOME=str(t),LC_ALL='C',
        XDG_STATE_HOME=str(t/'state'),XDG_CONFIG_HOME=str(t),XDG_RUNTIME_DIR=str(rt),
        PIPEWIRE_RUNTIME_DIR=str(rt),PIPEWIRE_REMOTE='banana-front',
        PIPEWIRE_CONFIG_DIR=str(share/'pipewire'),PIPEWIRE_MODULE_DIR=str(lib/'pipewire-0.3'),
        SPA_PLUGIN_DIR=str(lib/'spa-0.2'),WIREPLUMBER_CONFIG_DIR=str(share/'wireplumber'),
        WIREPLUMBER_DATA_DIR=str(share/'wireplumber'),WIREPLUMBER_MODULE_DIR=str(lib/'wireplumber-0.5'),
        ALSA_PLUGIN_DIR=str(lib/'alsa-lib'),ALSA_CONFIG_PATH=str(t/'server.conf'),
        DBUS_SESSION_BUS_ADDRESS='unix:path='+str(t/'nosession'),DBUS_SYSTEM_BUS_ADDRESS='unix:path='+str(t/'nosystem'))
    if args.prime:env["TEST_PRIME"]="1"
    ld=':'.join(map(str,[lib,root/'usr/lib',root/'lib']))
    guest=t/'guest'
    (guest/'run/banana').mkdir(parents=True)
    (guest/'lib').symlink_to(root/'lib')
    if args.cold:
        route=guest/'run/banana/front-audio/playback.conf'
        route.parent.mkdir()
        route.write_text((t/'client.conf').read_text())
        client=guest/'usr/share/banana/front-audio/client.conf'
        client.parent.mkdir(parents=True)
        import hashlib
        original=args.cold.read_bytes()
        if hashlib.sha256(original).hexdigest()!='cd06e95a3244248ff1ddd103ee15e3eb69d8ca94da90a4da2f3c6e1e5858580f':
            raise ValueError('expected Layout51 client.conf')
        client.write_bytes(original)
    else:
        (guest/'run/banana/asound.conf').write_text((t/'client.conf').read_text())
    def cmd(name,*params):
        return ['qemu-aarch64','-cpu','cortex-a53','-L',str(guest),'-E','LD_LIBRARY_PATH='+ld,
                str(stage/'usr/bin'/name),*params]
    processes=[]
    def start(name,*params):
        with (t/(name+'.log')).open('wb') as f:
            processes.append(sp.Popen(cmd(name,*params),env=env,stdout=f,stderr=f))
    def wait(predicate):
        deadline=time.monotonic()+25
        while time.monotonic()<deadline:
            if any(p.poll() is not None for p in processes):raise RuntimeError('audio process exited')
            if predicate():return
            time.sleep(.1)
        raise TimeoutError('audio startup')
    def ready():
        q=sp.run(cmd('wpctl','inspect','@DEFAULT_AUDIO_SINK@'),env=env,capture_output=True,timeout=8)
        (t/'wpctl.log').write_bytes(q.stderr)
        return q.returncode==0 and b'banana-local' in q.stdout
    frames=[960,11520,480]
    if args.nes:
        import nes_tone
        reference=nes_tone.direct(cmd,env,root,t,args.nes)
    try:
        start('pipewire','-c',str(t/'sink.conf'))
        wait(lambda:(rt/'banana-front').is_socket())
        start('wireplumber','--profile=main-embedded')
        wait(ready)
        if args.gain:
            from gain import exercise_gain
            if args.guard_writer:
                wait(lambda: pcm.exists() and pcm.stat().st_size > 0)
                fd = os.open(pcm, os.O_PATH | os.O_NOFOLLOW | os.O_CLOEXEC)
                def validate(ref):
                    if not os.path.samestat(os.fstat(ref), pcm.lstat()):
                        raise ValueError('output file replaced')
                try:
                    server=processes[0]
                    exercise_gain(cmd,env,t/'client.conf',(server,fd,validate))
                    print('PASS owned sink writer and volume transitions')
                finally:
                    os.close(fd)
            else:
                exercise_gain(cmd,env,t/'client.conf')
        elif not args.cold:
            for ident,n in enumerate(frames,1):
                sp.run(cmd(Path('probe').resolve(),str(ident),str(n)),env=dict(env,ALSA_CONFIG_PATH=str(t/'client.conf')),check=True,timeout=15)
                if args.idle_check:
                    # Inspect only our file sink, never the host sound devices.
                    natural=args.idle_check in ('original','candidate')
                    if natural and ident!=1:
                        time.sleep(.25)
                        continue
                    time.sleep(185 if natural else 3)
                    fds=Path('/proc')/str(processes[0].pid)/'fd'
                    held=False
                    for fd in fds.iterdir():
                        try:
                            held |= fd.samefile(pcm)
                        except FileNotFoundError:
                            continue
                    print('after idle',ident,'sink open',held,flush=True)
                    if held != (args.idle_check in ('keep','candidate')):
                        raise ValueError('unexpected sink lifetime')
                else:
                    time.sleep(.2)
        if args.handoff:
            import handoff
            handoff.run(cmd,env,root,t,args.nes,args.phase_trace)
            time.sleep(.2)
        elif args.menu:
            q=sp.run(cmd(Path('menu-cold' if args.cold else 'menu').resolve(),str(root/'usr/share/banana/rnds/sounds')),env=dict(env,ALSA_CONFIG_PATH='/usr/share/banana/front-audio/client.conf' if args.cold else str(t/'client.conf')),capture_output=True,timeout=12)
            (t/'menu.log').write_bytes(q.stderr)
            q.check_returncode()
            time.sleep(.2)
        if any(p.poll() is not None for p in processes):raise RuntimeError('audio process exited')
    finally:
        for p in reversed(processes):
            p.terminate()
            try:p.wait(timeout=4)
            except sp.TimeoutExpired:p.kill();p.wait()
    if args.cold and not pcm.is_file():
        raise ValueError("no menu audio on the dedicated playback route")
    raw=pcm.read_bytes()
    if len(raw)%(bits//4):raise ValueError('partial frame')
    buf=array('i' if bits==32 else 'h',raw)
    if bits==32:buf=array('h',(v>>16 for v in buf))
    print(fmt,len(buf)//2,'frames captured')
    if args.gain:
        from gain import verify_gain
        verify_gain(buf)
        return
    if args.cold:
        split=0
    elif args.menu:
        # ALSA's file plugin may not flush the final period until shutdown.
        active=[i for i in range(0,len(buf),2) if abs(buf[i])>200]
        if len(active)<sum(frames):raise ValueError("short recording")
        split=active[sum(frames)-1]+2
    else:split=len(buf)
    if args.idle_check in ('control','original'):
        # Reopening ALSA's file plugin truncates it. This is not speaker loss.
        if not buf or not any(abs(v)>200 for v in buf):
            raise ValueError('control did not produce audio')
        print('PASS idle control released sink')
        return
    if not args.cold:verify(buf[:split],frames)
    if args.menu:
        marker=[i for i in range(split,len(buf),2) if abs(buf[i])>80]
        blocks=[]
        for i in marker:
            if not blocks or i-blocks[-1][-1]>9600:blocks.append([])
            blocks[-1].append(i)
        print('menu active frames',list(map(len,blocks)))
        if args.handoff:
            if args.nes:
                if len(blocks)!=5:raise ValueError("expected five audio groups")
                nes_tone.compare(buf,blocks[2][0],reference)
                blocks=nes_tone.verify(buf,blocks)
            else:
                blocks=handoff.verify(buf,blocks)
            marker=[i for b in blocks for i in b]
        if len(blocks)!=(4 if args.handoff else 2) or not all(len(b)>100 for b in blocks):raise ValueError('missing menu cue')
        if any(abs(buf[i]-buf[i+1])>8 for i in marker):raise ValueError('mono routing')
        for block,name in zip(blocks,("scroll.wav","select.wav")*(len(blocks)//2)):
            compare(buf,block,root/"usr/share/banana/rnds/sounds"/name)


def xruns(log):
    """Count graph and client warnings separately. Ignore graph state continuation lines."""
    if not log.is_file():
        return None,None
    rows=log.read_bytes().lower().splitlines()
    graph=sum(b'graph xrun' in line for line in rows)
    target=sum(b'debug_xrun_target' in line or
               (b'xrun state:' in line and b'debug_xrun_graph' not in line)
               for line in rows)
    return graph,target

if __name__=='__main__':
    parser=argparse.ArgumentParser()
    for key in ['root','stage','config']:parser.add_argument(key,type=Path)
    mode=parser.add_mutually_exclusive_group()
    mode.add_argument('--menu',action='store_true')
    mode.add_argument('--idle-check',choices=('control','keep','original','candidate'))
    mode.add_argument('--gain',action='store_true')
    parser.add_argument("--prime",action="store_true")
    mode.add_argument('--cold',type=Path,metavar='CLIENT_CONF')
    parser.add_argument('--handoff',action='store_true')
    parser.add_argument('--nes', choices=('fceumm','banananes'))
    parser.add_argument('--continuous',action='store_true',
                        help='keep the temporary file sink processing between clients')
    parser.add_argument('--require-clean',action='store_true',
                        help='fail on logged PipeWire graph or client xruns even when waveform checks pass')
    parser.add_argument('--phase-trace',action='store_true')
    parser.add_argument('--guard-writer',action='store_true')
    args=parser.parse_args()
    if args.guard_writer and not (args.gain and args.continuous):
        parser.error('--guard-writer requires --gain --continuous')
    if args.idle_check and (args.continuous or not args.prime):
        parser.error('idle comparison requires --prime without --continuous')
    if args.nes:args.handoff=True
    if args.phase_trace and not args.handoff:parser.error('--phase-trace requires --nes or --handoff')
    if args.handoff and not args.cold:parser.error('--handoff requires --cold CLIENT_CONF')
    if args.cold:
        if args.prime or Path('/run/banana/asound.conf').exists():
            parser.error('cold test requires no priming delay or host route')
        args.menu=True
    for bits in ((16,) if args.idle_check in ('original','candidate') else (16,32)):
        t=Path(tempfile.mkdtemp(prefix='sm-pcm-',dir='/tmp'))
        print(t,flush=True)
        try:
            exercise(args,t,bits)
        finally:
            log=t/'pipewire.log'
            count,target=xruns(log)
            print('PipeWire target xrun messages:',target,flush=True)
            print('PipeWire graph xrun messages:',count,flush=True)
        if args.require_clean and (count,target)!=(0,0):
            raise ValueError('missing PipeWire log or graph/client xrun reported')
