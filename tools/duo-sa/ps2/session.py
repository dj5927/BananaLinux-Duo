"""Local read-only report for one Lite log directory. Never echo log text."""
import collections,json,os,re,stat,sys
from pathlib import Path
from capture import event,HEADER

AUDIO={'config_ms','open_ms','drop_ms','hw_free_ms','closed_by_ms','wake_prepare_ms',
       'resume_prepare_ms','write-stall_ms','setup_ms','accepted_ms','close_ms','safe_preflight_ms','residual_wait_ms','release_wait_ms'}
DISPLAY={'select_to_request_ms','route_read_ms','post_audio_prelease_ms','companion_input_close_ms',
         'perf_nas_ms','fork_prep_ms','reap_to_cleanup_ms','nas_ms','nds_ms','owner_cleanup_ms',
         'log_read_ms','log_print_ms','display_open_ms','stats_lock_ms','stats_mutation_ms',
         'stats_sync_ms','since_signal_ms','precompose_ms','select_to_fork_ms','drm_drain_ms','audio_preflight_ms','audio_residual_ack_wait_ms',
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

class MenuTrace:
    """Pair launcher acknowledgements per run. Do not expose IDs or raw lines."""
    control=re.compile(rb'Owner ARMSX2 control ([1-9][0-9]{0,18}) (pause|resume) 1 menu_token=([1-9][0-9]{0,9})')
    result=re.compile(rb'Owner ARMSX2 result ([1-9][0-9]{0,18}) (pause|resume) (pause_ok|resume_ok|failed|blocked) menu_token=([1-9][0-9]{0,9})')
    def __init__(self):
        self.pending=None
        self.seq=self.token=0
        self.paused=False
        self.stats=collections.Counter()
    def feed(self,raw):
        line=raw.strip()
        if b'PS2: native game settings not saved' in line:
            self.stats['ini_errors']+=1
        req=self.control.fullmatch(line)
        if req:
            seq,op,token=int(req[1]),req[2],int(req[3])
            if self.pending:self.stats['missing_reply']+=1
            self.pending=None
            if seq<=self.seq or not self.token<token<=2147483647:
                self.stats['invalid_request']+=1
                return
            self.seq,self.token=seq,token
            self.pending=op
            return
        ack=self.result.fullmatch(line)
        if not ack:return
        op,token=ack[2],int(ack[4])
        # A pending resume can adopt a newer UI token without another VM command.
        retry=op==b'resume' and self.token<token<=2147483647
        if self.pending!=op or self.seq!=int(ack[1]) or (token!=self.token and not retry):
            self.stats['unmatched_reply']+=1
            return
        if retry:self.stats['resume_retargeted']+=1
        self.token=token
        self.pending=None
        if ack[3]!=op+b'_ok':
            self.stats['not_accepted']+=1
        elif op==b'pause':
            if self.paused:self.stats['repeated_pause']+=1
            self.paused=True
        elif self.paused:
            self.stats['paired_resume']+=1
            self.paused=False
        else:self.stats['unpaired_resume']+=1
    def finish(self):
        if self.pending:self.stats['missing_reply']+=1
        if self.paused:self.stats['paused_at_log_end']+=1
        return self.stats

def report(folder):
    values=collections.defaultdict(list)
    counts=collections.Counter()
    pending_fork=None
    for raw in lines(folder/'banana-ui.log'):
        text=raw.decode('ascii','replace').strip()
        if 'PS2 menu handshake failed, recovery=' in text:counts['ps2_handshake_fail']+=1
        _,tag,msg=text.partition('menu-audio ')
        if tag:
            label='audio'
            fields=AUDIO
            if msg.startswith('handoff refused:'):counts['handoff_refused']+=1
            if msg.startswith('route-not-ready '):counts['audio_route_timeout']+=1
            if msg.startswith('prime-retry '):counts['audio_prime_retry']+=1
            if msg.startswith('write-stall_ms='):counts['audio_write_stall']+=1
            if re.search(r'(?:^| )(?:drop|free|close)_rc=-[1-9]',msg):
                counts['audio_close_error']+=1
            if re.search(r'\brc=-[1-9]',msg):
                key = ('audio_write_error' if msg.startswith(('write-stall_ms=', 'repeated-write-error '))
                       else 'audio_setup_error')
                counts[key]+=1
        else:
            _,tag,msg=text.partition('duo-latency ')
            if not tag:continue
            label='display'
            fields=DISPLAY
            prior_fork,pending_fork=pending_fork,None
            if msg.startswith('event=game-return ') and 'confirmed=0' in msg:
                counts['unconfirmed_return']+=1
                continue
        for name,number in re.findall(r'(?:^| )([a-z_-]+_ms)=([0-9]{1,9}(?:\.[0-9]{1,6})?)(?= |$)',msg):
            if name not in fields:continue
            prefix=label
            if label=='display' and name=='request_to_fork_ms':
                if msg.startswith('event=guest-fork '):
                    pending_fork=float(number)
                elif msg.startswith('event=launch-phases ') and prior_fork==float(number):
                    continue  # Already emitted by the preceding guest-fork.
            if label=='display' and name=='compose_ms' and msg.startswith('event=return-fresh-'):
                prefix+='.present'
            if label=='audio' and name in ('setup_ms','config_ms','open_ms'):
                prefix+='.'+next((k for k in ('prime','first-cue') if msg.startswith(k+' ')),'other')
            values[prefix+'.'+name].append(float(number))
    runs=[]
    for raw in lines(folder/'owner-armsx2.log'):
        header=HEADER.match(raw)
        if header:
            trace=MenuTrace()
            runs.append(dict(menu=trace,output=header[1].decode(),counts=collections.Counter(),values=collections.defaultdict(list)))
            continue
        if not runs:continue
        trace.feed(raw)
        item=event(raw)
        if not item:continue
        run=runs[-1]
        for k in ('publish','speed_pct','queue_age_ms','gpu_ms'):
            if k in item:run['values'][k].append(item[k])
        if 'command' in item:run['counts'][item['command']+'.'+item['result']]+=1
        if 'command_timeout' in item:run['counts'][item['command_timeout']+'.timeout']+=1
        if 'first_frame_timeout' in item:run['counts']['first_frame_timeout']+=1
    for run in runs:
        run['menu']=run['menu'].finish()
        run['values']=summary(run['values'])
    return dict(timing=summary(values),events=counts,ps2=runs,
                audio_acceptance_is_speaker_latency=False,display_trace_present=any(k.startswith('display.') for k in values))
if __name__=='__main__':
    try:print(json.dumps(report(Path(sys.argv[1])),indent=2))
    except (ValueError,OSError,IndexError):sys.exit('Supply a readable directory with regular Lite logs up to 32 MiB each')
