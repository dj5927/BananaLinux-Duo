"""Replay the first A/B switch in a temporary directory. No device writes."""
import json, re, stat, subprocess, sys, tempfile
from pathlib import Path

DTB='sm6125-retroid-pocket-duo-lite.dtb'
def need(ok,msg):
    if not ok:raise ValueError(msg)
def run(*cmd):
    return subprocess.check_output(cmd)
def replay(raw,helper,work,stage=None):
    need(stat.S_ISREG(raw.lstat().st_mode),'regular image only')
    parts=json.loads(run('sfdisk','-J',raw))['partitiontable']
    need(parts['label']=='gpt' and parts['sectorsize']==512,'GPT')
    boot,a,b=parts['partitions']
    need([(x['name'],x['start'],x['size']) for x in (boot,a,b)]==
         [('boot',32768,524288),('banana-root-a',557056,2097152),('banana-root-b',2654208,2097152)],'layout')
    need(a['uuid']!=b['uuid'],'duplicate UUID')
    fat=str(raw)+'@@'+str(boot['start']*512)
    for name in ('Image','dtbs/qcom/'+DTB,'loader/entries/banana.conf'):
        p=work/name
        p.parent.mkdir(exist_ok=True,parents=True)
        run('mcopy','-i',fat,'::/'+name,p)
    entry=work/'loader/entries/banana.conf'
    backup=entry.with_name('banana-recovery.conf')
    original=entry.read_bytes()
    def check(file,slot,part):
        lines=file.read_text().splitlines()
        need(lines[1:3]==['linux /'+slot+'/Image','devicetree /'+slot+'/'+DTB],'boot files')
        need(re.findall(r'\broot=([^ ]+)',lines[3])==['PARTUUID='+part['uuid'].lower()],'root UUID')
    script=work/'helper.sh'
    script.write_text(helper.read_text().replace('/boot',str(work)))
    def call(cmd):
        subprocess.run(['sh','-ec','fail(){ echo "$*" >&2;exit 1; }; boot_rw(){ :; }; boot_ro(){ :; }; sync(){ :; }; DISK="$2"; . "$1"; '+cmd,
                        'fixture',script,raw],check=True)
    # A failed copy from an earlier attempt may be nonempty and stale.
    (work/'a').mkdir()
    for name in ('Image',DTB):
        dest=work/'a'/name
        dest.write_bytes(b'stale')
        try:call('SLOT=a;duolite_prepare')
        except subprocess.CalledProcessError:pass
        else:raise ValueError('stale recovery copy accepted: '+name)
        need(entry.read_bytes()==original and not backup.exists(),'published invalid recovery')
        dest.unlink()
    call('SLOT=a;duolite_prepare')
    need(entry.read_bytes()==original,'changed running entry')
    check(backup,'a',a)
    for name,source in [('Image','Image'),(DTB,'dtbs/qcom/'+DTB)]:
        need((work/'a'/name).read_bytes()==(work/source).read_bytes(),'recovery copy')
    (work/'b').mkdir()
    for name in ('Image',DTB):
        data = (stage/name).read_bytes() if stage else b'synthetic fixture'
        need(data,'empty slot B asset')
        (work/'b'/name).write_bytes(data)
    call('SLOT=a;set_default b')
    check(entry,'b',b)
    check(backup,'a',a)
    call('SLOT=b;duolite_prepare b;set_default a')
    check(entry,'a',a)
    check(backup,'b',b)
    print('PASS factory files, original kernel and DTB retained, UUID switch A -> B -> A with', 'staged B' if stage else 'simulated B')
if __name__=='__main__':
    with tempfile.TemporaryDirectory() as tmp:
        replay(Path(sys.argv[1]).resolve(strict=True),Path(sys.argv[2]),Path(tmp))
