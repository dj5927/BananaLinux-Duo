"""Read-only inspection of SM7750 audio candidates. No module insertion or ALSA writes."""
import hashlib,json,re,subprocess,sys
from pathlib import Path

def require(ok,label):
    if not ok:raise ValueError(label)

def digest(base,name):
    path=base/name
    require(path.resolve(strict=True)==path and path.is_file() and path.stat().st_size>0,name)
    with path.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()

def topology(text):
    def one(pattern,src):
        matches=re.findall(pattern,src,re.M)
        require(len(matches)==1,pattern)
        return matches[0]
    def codec(name):
        return one('compatible = "'+name+'";([^{}]+)',text)
    def handle(block):
        return int(one(r'phandle = <(0x[0-9a-f]+)>;',block),16)
    def link(name):
        rule=r'link-name = "'+name+r'";[^;]*;[^;]*;[^;]*;[^;]*;\s*codec\s*\{\s*sound-dai = <([^>]+)>;'
        return [int(x,0) for x in one(rule,text).split()]
    model=one(r'^\tmodel = "Retroid Pocket (Duo(?: Lite Plus)?)";',text)
    require('model = "ELIZA-RetroidPocket-I2S";' in text,'card')
    amps={}
    for block in re.findall('compatible = "awinic,aw88166";([^{}]+)',text):
        side=one('sound-name-prefix = "SPK_([LR])";',block)
        require(side not in amps and 'awinic,sync-flag;' in block,'amp pair')
        require(int(one(r'awinic,audio-channel = <(0x[0-9a-f]+)>;',block),16)==int(side=='L'),'channel')
        require('firmware-name = "qcom/sm7750/retroidpocket/duo/aw883xx_acf.bin";' in block,'amp firmware')
        amps[side]=handle(block)
    jack=handle(codec('everest,es8326'))
    require(len(set(amps.values())|{jack})==3 and link('Primary MI2S Playback')==[amps['L'],0,amps['R'],0],'stereo')
    require(link('Quaternary MI2S Playback')==[jack],'headphone')
    return 'retroid-'+model.lower().replace(' ','-')

def audit(root,model):
    shared=root/'usr/share/banana/sm7750'
    plan=root/'usr/libexec/banana/sm7750/early-preload-manifest.json'
    receipt=json.loads((shared/'shared-profiles'/model/'preload.json').read_bytes())
    require(receipt['profile']==model and receipt['manifest_sha256']==digest(plan.parent,plan.name),'profile')
    m=json.loads(plan.read_bytes())
    release=m['kernel_base']
    require(release==receipt['kernel_release']=='7.2.6','kernel release')
    base=root/'lib/modules'/release
    fw=shared/'shared-firmware-views'/model
    modules={}
    files={}
    for feature in ('pas','audio'):
        spec=m['features'][feature]
        require(model in spec['profiles'],feature)
        for name in spec['firmware']:files[name]=digest(fw,name)
        for module in spec['modules']:
            cmd=['modprobe','-C','/dev/null','-d',str(root),'-S',release,'--show-depends',module['module']]
            lines=subprocess.check_output(cmd,text=True).splitlines()
            require(lines,module['module'])
            for line in lines:
                kind,path,*args=line.split()
                require(kind=='insmod' and not args,line)
                name=str(Path(path).relative_to(base))
                modules[name]=digest(base,name)
    data=(fw/'qcom/eliza/ELIZA-RetroidPocket-I2S-tplg.bin').read_bytes()
    for name in (b'Primary MI2S Playback',b'Quaternary MI2S Playback',b'MultiMedia1 Playback',b'PRIMARY_MI2S_RX Audio Mixer',b'QUATERNARY_MI2S_RX Audio Mixer'):
        require(name+b'\x00' in data,name)
    return dict(model=model,active_features=receipt['features'],firmware=files,modules=modules,physical_tested=False)

if __name__=='__main__':
    _,root,dtc,*inputs=sys.argv
    models=[topology(subprocess.check_output([dtc,'-q','-I','dtb','-O','dts',p],text=True)) for p in inputs]
    require(sorted(models)==['retroid-duo','retroid-duo-lite-plus'],'model pair')
    print(json.dumps([audit(Path(root).resolve(),model) for model in models],sort_keys=True,indent=2))
