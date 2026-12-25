"""Local read-only report for one Lite log directory. Never echo log text."""
import collections,json,os,re,stat,sys
from pathlib import Path
from capture import event,HEADER

AUDIO={'setup_ms','accepted_ms','close_ms','safe_preflight_ms','residual_wait_ms','release_wait_ms'}
DISPLAY={'select_to_fork_ms','drm_drain_ms','audio_preflight_ms','audio_residual_ack_wait_ms',
         'lease_fifo_ms','request_to_fork_ms','quit_to_exit_ms','since_exit_ms','compose_ms'}
def lines(path):
    try:fd=os.open(path,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK)
    except (FileNotFoundError,PermissionError):return
    with os.fdopen(fd,'rb') as f:
        st=os.fstat(fd)
        if not stat.S_ISREG(st.st_mode):raise ValueError('regular log required')
        if st.st_size>32*1024*1024:raise ValueError('log too large')
        remaining=st.st_size
        skip=False
        while remaining:
            line=f.readline(min(4096,remaining))
            if not line:break
            remaining-=len(line)
            drop=skip
            skip=not line.endswith(b'\n')
            if not skip and not drop:yield line

def summary(values):
    result={}
    for name,samples in sorted(values.items()):
        ordered=sorted(samples)
        result[name]=dict(n=len(samples),first=samples[0],last=samples[-1],
                          min=ordered[0],p95=ordered[(95*len(samples)-1)//100],max=ordered[-1])
    return result

def report(folder):
    values=collections.defaultdict(list)
    counts=collections.Counter()
    for raw in lines(folder/'banana-ui.log'):
        text=raw.decode('ascii','replace').strip()
        if 'PS2 menu handshake failed, recovery=' in text:counts['ps2_handshake_fail']+=1
        _,tag,msg=text.partition('menu-audio ')
        if tag:
            label='audio'
            fields=AUDIO
            if msg.startswith('handoff refused:'):counts['handoff_refused']+=1
            if re.search(r'\brc=-[1-9]',msg):counts['audio_setup_error']+=1
        else:
            _,tag,msg=text.partition('duo-latency ')
            if not tag:continue
            label='display'
            fields=DISPLAY
            if msg.startswith('event=game-return ') and 'confirmed=0' in msg:
                counts['unconfirmed_return']+=1
                continue
        for name,number in re.findall(r'(?:^| )([a-z_]+_ms)=([0-9]{1,9}(?:\.[0-9]{1,6})?)(?= |$)',msg):
            if name not in fields:continue
            prefix=label
            if label=='audio' and name=='setup_ms':
                prefix+='.'+next((k for k in ('prime','first-cue') if msg.startswith(k+' ')),'other')
            values[prefix+'.'+name].append(float(number))
    runs=[]
    for raw in lines(folder/'owner-armsx2.log'):
        header=HEADER.match(raw)
        if header:
            runs.append(dict(output=header[1].decode(),counts=collections.Counter(),values=collections.defaultdict(list)))
            continue
        if not runs:continue
        item=event(raw)
        if not item:continue
        run=runs[-1]
        for k in ('publish','speed_pct','queue_age_ms','gpu_ms'):
            if k in item:run['values'][k].append(item[k])
        if 'command' in item:run['counts'][item['command']+'.'+item['result']]+=1
        if 'command_timeout' in item:run['counts'][item['command_timeout']+'.timeout']+=1
        if 'first_frame_timeout' in item:run['counts']['first_frame_timeout']+=1
    for run in runs:run['values']=summary(run['values'])
    return dict(timing=summary(values),events=counts,ps2=runs,
                audio_acceptance_is_speaker_latency=False,display_trace_present=any(k.startswith('display.') for k in values))
if __name__=='__main__':
    try:print(json.dumps(report(Path(sys.argv[1])),indent=2))
    except (ValueError,OSError,IndexError):sys.exit('Supply a readable directory with regular Lite logs up to 32 MiB each')
