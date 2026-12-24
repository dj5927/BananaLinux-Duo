#!/usr/bin/env python3
"""Static actual target-finalize + owner-clean sealed root check; never launch."""
import hashlib,json,os,re,runpy,stat,subprocess,sys
from pathlib import Path,PurePosixPath
M=runpy.run_path(str(Path(__file__).with_name('public-rootfs-metadata-witness.py')))
g=M['g'];need=g['need'];canon=g['canon'];digest=g['digest']
INSTALLED={
 'bananads':'usr/bin/bananads',
 'easyrpg':'usr/lib/banana/duolite-easyrpg/easyrpg/easyrpg-player',
 'kyuhachi':'usr/lib/banana/kyuhachix/runtime-0.8.1-duolite/kyuhachi-x',
}
INERT={
 'gbads':('banana-gbads-2b7130a3b9499c699ca67a2714766ed409339a89','gba-ds'),
 'duckstation':('banana-duckstation-legacy-bfa792ddbff11c102521124f235ccb310cac6e6a','duckstation-nogui'),
}
def staged_path(root,rel):
    need(g['path_ok'](rel),'unsafe target path')
    pending=list(PurePosixPath(rel).parts);parts=[];hops=0
    while pending:
        name=pending.pop(0)
        if name in ('','.'):continue
        if name=='..':
            need(parts,'target symlink escapes root');parts.pop();continue
        p=root.joinpath(*parts,name)
        try:mode=p.lstat().st_mode
        except FileNotFoundError:return None
        if stat.S_ISLNK(mode):
            hops+=1;need(hops<=32,'target symlink cycle')
            value=os.readlink(p)
            need(value and not re.search(r'[\\\x00-\x1f\x7f]',value) and '//' not in value,'unsafe target symlink')
            link=PurePosixPath(value)
            if link.is_absolute():parts=[];pending=list(link.parts[1:])+pending
            else:pending=list(link.parts)+pending
        else:
            need(not pending or stat.S_ISDIR(mode),'target path component not directory')
            parts.append(name)
    p=root.joinpath(*parts)
    need(p.resolve(strict=True)==p and p.is_relative_to(root),'target path escaped')
    return p
def readelf(p,*flags):
    r=subprocess.run(['/usr/bin/readelf','-W',*flags,str(p)],capture_output=True,text=True,timeout=30,check=True)
    need(not r.stderr,'readelf diagnostics '+p.name)
    return r.stdout
def elf(p,shared=False):
    text=readelf(p,'-h','-l','-d')
    need(re.search(r'Class:\s+ELF64',text) and re.search(r'Machine:\s+AArch64',text) and
         re.search(r'Type:\s+'+('DYN' if shared else '(EXEC|DYN)'),text),'not exact AArch64 ELF '+p.name)
    need(not re.search(r'\((?:RPATH|RUNPATH)\)',text),'unexpected final ELF RPATH '+p.name)
    if not shared:
        need(re.findall(r'Requesting program interpreter:\s*([^\]]+)\]',text)==['/lib/ld-linux-aarch64.so.1'],'unexpected target interpreter '+p.name)
    return sorted(set(re.findall(r'\(NEEDED\).*?\[([^\]]+)\]',text)))
def seal(work):
    work=Path(work).resolve(strict=True)
    need(M['integrated_mode'](work),'integrated exact lock missing')
    M['check_legal_downloads'](work,combined=True)
    # Repeated actual legal receipt must be successful; no reuse of prior failed
    # post-guard observation as a build approval.
    r=json.loads(g['safe_file'](work,'five-sa-integrated-legal.json').read_text())
    need(r['exit_code']==0 and not any(r['errors'].values()),'integrated successful legal receipt missing')
    out=work/'out';root=out/'target'
    need(root.is_dir() and root.resolve(strict=True)==root,'target-finalize root not exact')
    image=g['safe_file'](out,'images/rootfs.squashfs')
    # Pinned Linux package's INSTALL_IMAGES_CMDS installs Image and the exact
    # selected DTB during target dependencies. No SD/disk image, OTA, SDK or
    # release bundle. Nothing is published from this job.
    names={x.name for x in (out/'images').iterdir()}
    need('rootfs.squashfs' in names and names<={'rootfs.squashfs','Image','sm6125-retroid-pocket-duo-lite.dtb'},'unexpected integrated output image')
    def packed(rel):return subprocess.check_output(['unsquashfs','-cat',str(image),rel],timeout=60)
    need(packed('etc/banana/owner-root-incomplete')==b'duolite-owner-clean-root-not-bootable-v1\n','missing nonbootable owner marker')
    listing=subprocess.check_output(['unsquashfs','-lln',str(image)],text=True,timeout=180)
    packed_names=set()
    for line in listing.splitlines():
        if 'squashfs-root/' not in line:continue
        name=line.split('squashfs-root/',1)[1].split(' -> ',1)[0];packed_names.add(name)
        if name in ('lib/firmware','usr/lib/firmware') or name.startswith(('lib/firmware/','usr/lib/firmware/')):
            need(line.startswith('d'),'firmware payload in sealed root')
    forbidden=('etc/banana/update-enabled','usr/libexec/banana/duolite-ota-feed','etc/banana/duolite-ra-vulkan-qualified',
               'etc/banana/duolite-easyrpg-owner-qualified','etc/banana/duolite-easyrpg-package-qualified.json',
               'etc/banana/duolite-gbads-owner-qualified','usr/libexec/banana/run-gbads-lite',
               'usr/lib/banana/gbads/lite/gba-ds','usr/lib/banana/duckstation/duckstation-nogui',
               'usr/bin/drastic','usr/lib/superdrastic','usr/share/drastic')
    need(not any(x in packed_names or any(y.startswith(x+'/') for y in packed_names) for x in forbidden),'unexpected installed engine/physical/OTA marker')
    registry=packed('etc/banana/systems.conf').decode()
    need(not any(re.search(r'^\['+k+r'\]$',registry,re.M) for k in ('nds','easyrpg')),'unqualified standalone shelf admitted')
    sections={k:v for k,v in re.findall(r'^\[([^]]+)\]\n(.*?)(?=^\[|\Z)',registry,re.M|re.S)}
    need('run = /usr/libexec/banana/run-retroarch kairo98 %ROM%' in sections.get('pc98','') and
         'run = /usr/libexec/banana/run-retroarch gpsp %ROM%' in sections.get('gba','') and
         'run = /usr/libexec/banana/run-ps1 %ROM%' in sections.get('psx',''),'existing core shelf routes changed')
    need('duckstation_sa' not in packed('etc/banana/settings.conf').decode().split('core.psx = ')[-1].splitlines()[0],
         'inert DuckStation selected by default')
    packed_hashes={}
    def match(p):
        rel=p.relative_to(root).as_posix();h=g['file_digest'](p)
        if rel not in packed_hashes:
            need(hashlib.sha256(packed(rel)).hexdigest()==h,'sealed extracted bytes differ '+rel)
            packed_hashes[rel]=h
        return h
    def closure(binary):
        direct=elf(binary);todo=set(direct)|{'ld-linux-aarch64.so.1'};seen={}
        while todo:
            need(len(todo|set(seen))<=256,'target ELF closure exceeds bound')
            n=min(todo);todo.remove(n)
            if n in seen:continue
            need(g['TOKEN'].fullmatch(n) and n not in ('.','..'),'unsafe target SONAME')
            candidates={p for d in ('lib','usr/lib','lib64','usr/lib64') if (p:=staged_path(root,d+'/'+n)) is not None}
            need(candidates and all(p.is_file() for p in candidates),'missing sealed target dependency '+n)
            hashes={match(p) for p in candidates}
            need(len(hashes)==1,'ambiguous sealed target dependency '+n)
            p=sorted(candidates)[0];deps=elf(p,shared=True)
            dyn=readelf(p,'-d')
            sons=re.findall(r'\(SONAME\).*?\[([^\]]+)\]',dyn)
            need(sons==[n] or (n=='ld-linux-aarch64.so.1' and not sons),'sealed SONAME mismatch '+n)
            seen[n]={'path':p.relative_to(root).as_posix(),'sha256':next(iter(hashes)),'bytes':p.stat().st_size,'needed':deps}
            todo|=set(deps)-set(seen)
        return {'direct':direct,'providers':seen,'providers_sha256':digest(canon(seen))}
    records={}
    for n,rel in INSTALLED.items():
        binary=g['safe_file'](root,rel)
        need(os.access(binary,os.X_OK),'installed native candidate not executable '+n)
        records[n]={'path':rel,'bytes':binary.stat().st_size,'sha256':match(binary),'closure':closure(binary)}
        print('SA_INTEGRATED_INSTALLED '+canon({'engine':n,**records[n]}).decode(),flush=True)
    inert={}
    for engine,(folder,name) in INERT.items():
        paths=[p for p in (out/'build'/folder).rglob(name) if p.is_file() and not p.is_symlink() and p.read_bytes()[:4]==b'\x7fELF']
        need(len(paths)==1,'missing/ambiguous inert compiled candidate '+engine)
        p=paths[0];deps=elf(p)
        inert[engine]={'sha256':g['file_digest'](p),'bytes':p.stat().st_size,'needed':deps,'scope':'compiled inert; no target install'}
        for q in root.rglob('*'):
            if not q.is_symlink() and q.is_file() and q.stat().st_size==p.stat().st_size:
                need(g['file_digest'](q)!=inert[engine]['sha256'],'inert executable installed under alternate name')
    # Exact installed notices for the three candidate recipes, independently
    # matched to actual 61-source notice witness.
    prior=json.loads(g['safe_file'](work,'legal-witness-plan.json').read_text())['new_package_notices']
    installed_notices={}
    prefixes={
        'usr/share/licenses/duolite-bananads/BANANADS-LICENSE':'licenses/bananads-b735f96b3acf8bfaba12004c7a7d53a3e95d5355/bananads/LICENSE',
        'usr/share/licenses/duolite-bananads/MELONDS-LICENSE':'licenses/bananads-b735f96b3acf8bfaba12004c7a7d53a3e95d5355/melonds/LICENSE',
        'usr/share/licenses/duolite-easyrpg/PLAYER-COPYING':'licenses/duo-easyrpg-player-409a0bff37f0049f93286ee2019d851301eb7506/COPYING',
        'usr/share/licenses/duolite-easyrpg/LIBLCF-COPYING':'licenses/duo-easyrpg-liblcf-016847fb32496c167eba6b2494e7f7867c87b339/COPYING',
    }
    kh='usr/lib/banana/kyuhachix/runtime-0.8.1-duolite/licenses/'
    for rel,n in {'LICENSE':'LICENSE','NOTICE.md':'NOTICE.md','licenses/FluidSynth_AUTHORS.txt':'FluidSynth_AUTHORS.txt',
      'licenses/FluidSynth_LICENSE_LGPL-2.1.txt':'FluidSynth_LICENSE_LGPL-2.1.txt','res/fonts/menu/LICENSE_Galmuri_OFL.md':'Galmuri-OFL.md',
      'res/fonts/menu/OFL_MGalmuri.txt':'MGalmuri-OFL.txt','legacy/work_t52i/shinonome16_LICENSE.txt':'Shinonome-LICENSE.txt'}.items():
        prefixes[kh+n]='licenses/banana-kyuhachi-0.8.1-banana-0.7.53/kyuhachi-x-0.8.1-linux/'+rel
    for rel,wanted in prefixes.items():
        h=match(g['safe_file'](root,rel))
        need(prior.get(wanted)==h,'installed notice differs from exact prior legal witness '+rel)
        installed_notices[rel]=h
    result={'scope':'integrated sealed nonbootable development root only; no device/runtime/redistribution/OTA',
      'rootfs_bytes':image.stat().st_size,'rootfs_sha256':g['file_digest'](image),
      'installed':records,'inert':inert,'installed_notice_count':len(installed_notices),
      'installed_notices_sha256':digest(canon(installed_notices)),'sealed_provider_paths':len(packed_hashes)}
    print('SA_INTEGRATED_SEALED_ROOT '+canon(result).decode(),flush=True)
if __name__=='__main__':
    try:seal(sys.argv[1])
    except (ValueError,OSError,subprocess.CalledProcessError) as e:sys.exit('REFUSED: '+str(e))
