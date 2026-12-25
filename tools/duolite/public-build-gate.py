#!/usr/bin/env python3
"""Fail-closed public source-only rootfs build gate. Never writes releases."""
import hashlib,json,os,re,stat,subprocess,sys
from pathlib import Path,PurePosixPath
from urllib.parse import urlsplit
from ipaddress import ip_address
LOCK='tools/duolite/public-build-lock.json'
WORKFLOW='.github/workflows/duolite-public-rootfs.yml'
SA_WORKFLOW='.github/workflows/duolite-public-sa.yml'
QT_WORKFLOW='.github/workflows/duolite-public-qt.yml'
QT_WORKFLOW_SHA='2e94e776f8075be9386f7e43eaaea15eada97caf8ecba108ff7ec3d2d3ecd1ff'
SM_KERNEL_WORKFLOW='.github/workflows/sm7750-public-kernel-qualification.yml'
SM_KERNEL_WORKFLOW_SHA='8a3e900a9bcfb937bf2a08bf8f902eff3620bb92d007fb794d1403ad5e1666ed'
SM_COMMON_WORKFLOW='.github/workflows/sm7750-public-common-qualification.yml'
SM_COMMON_WORKFLOW_SHA='72b5f9063f754aaaa73d3043eb6b61eb09d7a82a5e86ef143ba01516e5744fdc'
SM_COMPILE_WORKFLOW='.github/workflows/sm7750-public-common-compile.yml'
SM_COMPILE_WORKFLOW_SHA='9c169cf715a6c7058ba29124085ca97c9ef9621fe03edf09a05b0cfbe6fa74a1'
DC_SATURN_LEGAL_WORKFLOW='.github/workflows/duolite-dc-saturn-legal.yml'
DC_SATURN_LEGAL_WORKFLOW_SHA='bfb04687e975f5dff9782e4bdf23930c35b0ec82d3fcf89f21f47c40399119bd'
DC_SATURN_COMPILE_WORKFLOW='.github/workflows/duolite-dc-saturn-compile.yml'
DC_SATURN_COMPILE_WORKFLOW_SHA='d9e833590e46a7b975639d0bcdedc8894f7d56e7ddd36b73863db9f7aaa032f2'
WORKFLOW_PATHS=frozenset((WORKFLOW,SA_WORKFLOW,QT_WORKFLOW,SM_KERNEL_WORKFLOW,SM_COMMON_WORKFLOW,SM_COMPILE_WORKFLOW,DC_SATURN_LEGAL_WORKFLOW,DC_SATURN_COMPILE_WORKFLOW))
KAIRO_PACKAGE='libretro-kairo98'
KAIRO_ARCHIVE='kairo98-banana-native-1.6.3-1.tar.gz'
KAIRO_DIRECTORY='system/kairo98'
KAIRO_SHA256='021ec5c90847c8cd5732bb048728b17f5043176932de7232d4e27da6d0050843'
OZONE_PACKAGE='retroarch'
OZONE_ARCHIVE='retroarch-ozone-selected-d9f969054dc7fbb6fa89519036d2b971e0855b51.tar.gz'
OZONE_DIRECTORY='system/retroarch-assets'
OZONE_SHA256='92bfe0a748130ac5f0e49306131acaf4ba55311c17d030ae1440e02b35613b5e'
GLSL_PACKAGE='retroarch-glsl-shaders'
GLSL_ARCHIVE='retroarch-glsl-selected-ce9a41242e27f41e16bc35c28943466cee3e8ff8.tar.gz'
GLSL_DIRECTORY='system/retroarch-shaders'
GLSL_SHA256='a9131611ccdd4897a7100140749ee6cf1eff6a9685f0de3005a7adf4f32d6616'
RIGHTS='docs/DUOLITE-PUBLIC-SOURCE-RIGHTS.json'
BUILDROOT='679b9ead7620bbf193620d1ebf56f53c1764d37a'
SCOPE='public-source-and-owner-clean-rootfs-build-only'
DIGEST=re.compile(r'[0-9a-f]{64}')
TOKEN=re.compile(r'[A-Za-z0-9._+~=-]+')
RUNTIME_LINKS={
    'system/rootfs/etc/asound.conf':'/run/banana/asound.conf',
    'system/rootfs/etc/machine-id':'/run/banana/machine-id',
    'system/rootfs/root/.ssh':'/run/banana/ssh',
}
def need(ok,msg):
    if not ok:raise ValueError(msg)
def digest(data):return hashlib.sha256(data).hexdigest()
def file_digest(p):
    with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def canon(obj):return json.dumps(obj,sort_keys=True,separators=(',',':'),ensure_ascii=True).encode()
def git(repo,*args):return subprocess.check_output(['git','-C',str(repo),*args])
def path_ok(name):
    return (isinstance(name,str) and name and not name.startswith('/') and '\\' not in name and
            not any(ord(c)<32 or ord(c)==127 for c in name) and
            not any(p in ('','.','..','.git') for p in name.split('/')) and
            PurePosixPath(name).as_posix()==name)
def safe_file(root,rel):
    need(path_ok(rel),'bad file path')
    p=root/rel
    need(p.is_file() and not p.is_symlink() and p.resolve(strict=True)==p,'missing/unsafe file '+rel)
    return p
def read_lock(meta,repo_name):
    need(meta.get('schema')=='duolite-public-build-lock-v2' and meta.get('scope')==SCOPE and
         meta.get('repository')==repo_name and meta.get('buildroot_commit')==BUILDROOT,
         'wrong public build lock identity')
    for key in ('source_inventory_sha256','download_graph_sha256','rights_sha256','legal_warnings_sha256'):
        need(isinstance(meta.get(key),str) and DIGEST.fullmatch(meta[key]),'incomplete lock '+key)
    workflows=meta.get('workflow_sha256')
    need(isinstance(workflows,dict) and WORKFLOW in workflows and set(workflows)<=WORKFLOW_PATHS and
         all(isinstance(h,str) and DIGEST.fullmatch(h) for h in workflows.values()),
         'missing or unexpected exact public workflow hash map')
    need(QT_WORKFLOW not in workflows or workflows[QT_WORKFLOW]==QT_WORKFLOW_SHA,
         'unreviewed Qt workflow hash')
    need(SM_KERNEL_WORKFLOW not in workflows or workflows[SM_KERNEL_WORKFLOW]==SM_KERNEL_WORKFLOW_SHA,
         'unreviewed SM7750 kernel workflow hash')
    need(SM_COMMON_WORKFLOW not in workflows or workflows[SM_COMMON_WORKFLOW]==SM_COMMON_WORKFLOW_SHA,
         'unreviewed SM7750 common workflow hash')
    need(SM_COMPILE_WORKFLOW not in workflows or workflows[SM_COMPILE_WORKFLOW]==SM_COMPILE_WORKFLOW_SHA,
         'unreviewed SM7750 compile workflow hash')
    need(DC_SATURN_LEGAL_WORKFLOW not in workflows or workflows[DC_SATURN_LEGAL_WORKFLOW]==DC_SATURN_LEGAL_WORKFLOW_SHA,
         'unreviewed DC/Saturn legal workflow hash')
    need(DC_SATURN_COMPILE_WORKFLOW not in workflows or workflows[DC_SATURN_COMPILE_WORKFLOW]==DC_SATURN_COMPILE_WORKFLOW_SHA,
         'unreviewed DC/Saturn compile workflow hash')
    for key in ('source_entry_count','package_count','download_count'):
        need(type(meta.get(key)) is int and meta[key]>0,'incomplete lock '+key)
    need(meta.get('rights_status')=='reviewed' and meta.get('rootfs_only') is True,
         'rights/rootfs review missing')
def link_ok(name,target):
    if target.startswith('/'):
        return RUNTIME_LINKS.get(name)==target
    if not target or '\\' in target or any(ord(c)<32 or ord(c)==127 for c in target):return False
    parts=list(PurePosixPath(name).parent.parts)
    for part in PurePosixPath(target).parts:
        if part=='..':
            if not parts:return False
            parts.pop()
        elif part not in ('','.'):parts.append(part)
    return '.git' not in parts
def inventory(repo,commit,src,meta):
    rows={}
    for row in git(repo,'ls-tree','-rz','--full-tree',commit).split(b'\0'):
        if not row:continue
        header,p=row.split(b'\t',1);mode,kind,oid=header.decode().split();name=p.decode()
        need(path_ok(name) and name not in rows and kind=='blob' and mode in ('100644','100755','120000'),
             'unexpected Git entry '+name)
        need(not name.startswith('ota/') and name!='ota' and
             (not name.startswith('.github/workflows/') or name in meta['workflow_sha256']),
             'private feed or extra workflow present')
        rows[name]=(mode,oid)
    for k in (LOCK,RIGHTS,*meta['workflow_sha256']):
        need(k in rows and rows[k][0]=='100644','missing reviewed metadata '+k)
    # Read every blob from the exact Git object; checkout bytes or tar symlinks
    # cannot redirect a source file. Source hash binds both mode and content.
    review=[]
    proc=subprocess.Popen(['git','-C',str(repo),'cat-file','--batch'],stdin=subprocess.PIPE,stdout=subprocess.PIPE)
    try:
        for name,(mode,oid) in sorted(rows.items()):
            proc.stdin.write((oid+'\n').encode());proc.stdin.flush()
            got,kind,n=proc.stdout.readline().decode().split()
            need(got==oid and kind=='blob','source object mismatch')
            data=proc.stdout.read(int(n));need(proc.stdout.read(1)==b'\n','truncated Git blob')
            need(hashlib.sha1(b'blob '+str(len(data)).encode()+b'\0'+data).hexdigest()==oid,'wrong Git blob bytes')
            if name==LOCK:continue
            if name in meta['workflow_sha256']:
                need(digest(data)==meta['workflow_sha256'][name],'unreviewed public workflow '+name);continue
            review.append([name,mode,digest(data)])
            if name==RIGHTS:need(digest(data)==meta['rights_sha256'],'rights digest mismatch')
            target=src/name
            target.parent.mkdir(parents=True,exist_ok=True)
            need(not target.exists() and not target.is_symlink(),'duplicate materialized path')
            if mode=='120000':
                value=data.decode();need(link_ok(name,value),'unreviewed unsafe source symlink '+name)
                target.symlink_to(value)
            else:
                with target.open('xb') as f:f.write(data)
                target.chmod(int(mode,8)&0o777)
    finally:
        proc.stdin.close();proc.stdout.close();need(proc.wait()==0,'Git blob read failed')
    need(len(review)==meta['source_entry_count'] and digest(canon(review))==meta['source_inventory_sha256'],
         'public source inventory changed: review and lock again')
    return review
def rights(src,meta):
    p=safe_file(src,RIGHTS)
    need(file_digest(p)==meta['rights_sha256'],'rights bytes changed')
    r=json.loads(p.read_text())
    need(r.get('schema')=='duolite-public-rights-v1' and r.get('scope')==SCOPE and
         r.get('source_review')=='reviewed' and r.get('omitted_payloads_review')=='reviewed' and
         isinstance(r.get('source_notices'),list) and r['source_notices'],
         'incomplete explicit source and omitted-payload rights review')
    for notice in r['source_notices']:safe_file(src,notice)
    need(isinstance(r.get('packages'),dict) and len(r['packages'])==meta['package_count'],
         'incomplete package rights matrix')
    return r
def stage(repo,commit,repo_name,work):
    repo=repo.resolve(strict=True);work=work.resolve(strict=True)
    need(re.fullmatch(r'[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+',repo_name),'invalid public repo')
    need(git(repo,'rev-parse','HEAD').decode().strip()==commit,'wrong checked-out commit')
    config=subprocess.run(['git','-C',str(repo),'config','--local','--name-only','--get-regexp',
                           r'^(http\..*\.extraheader|credential\..*|url\..*\.insteadof)$'],capture_output=True)
    need(config.returncode==1,'unsafe local credential config')
    try:meta=json.loads(git(repo,'show',commit+':'+LOCK))
    except subprocess.CalledProcessError:raise ValueError('REFUSED: reviewed public build lock missing; no cold fetch/build')
    read_lock(meta,repo_name)
    src=work/'source';src.mkdir(mode=0o700)
    review=inventory(repo,commit,src,meta)
    rights(src,meta)
    need(not (src/'.github/workflows').exists() and not (src/'ota').exists() and not (src/'.git').exists(),
         'public materialized source guard violated')
    (work/'lock.json').write_bytes(canon(meta))
    (work/'source-inventory.json').write_bytes(canon(review))
    print('PASS exact reviewed source inventory',len(review),'entries; candidate root only')
def hash_declarations(v,filename,br,src):
    found=set()
    for name in v.get('hashes',[]):
        p=Path(name)
        if not p.is_absolute():p=br/p
        p=p.resolve(strict=True)
        need(p.is_file() and (p.is_relative_to(br) or p.is_relative_to(src)),'unsafe package hash manifest')
        for line in p.read_text().splitlines():
            m=re.match(r'^sha256\s+([0-9a-f]{64})\s+'+re.escape(filename)+r'(?:\s|$)',line)
            if m:found.add(m.group(1))
    need(len(found)==1,'missing/conflicting SHA256 for '+filename)
    return found.pop()
def origin(u):
    need(isinstance(u,str),'bad download URI')
    url=u.split('+',1)[1] if u.startswith(('git+','http+','https+')) else u
    p=urlsplit(url)
    need(p.scheme in ('https','http') and p.hostname and not (p.username or p.password or p.query or p.fragment),
         'non-public or credential-bearing origin')
    host=p.hostname.lower()
    try:addr=ip_address(host)
    except ValueError:
        need('.' in host and not host.endswith(('.local','.localhost','.internal','.test','.invalid')) and
             re.fullmatch(r'[a-z0-9.-]+',host),'non-public origin hostname')
    else:need(addr.is_global,'non-public IP origin')
def repo_file_download(k,name,sub,urls,v,br,src):
    # The only local archive grants are exact reviewed source subsets.
    # Kairo and GLSL selected shader subset use SITE_METHOD=file; Ozone uses explicit file+file:// (cp, never wget).
    known={
        KAIRO_PACKAGE:(KAIRO_ARCHIVE,KAIRO_DIRECTORY,KAIRO_SHA256,'file+'),
        OZONE_PACKAGE:(OZONE_ARCHIVE,OZONE_DIRECTORY,OZONE_SHA256,'file+file://'),
        GLSL_PACKAGE:(GLSL_ARCHIVE,GLSL_DIRECTORY,GLSL_SHA256,'file+'),
    }
    need(k in known and sub==k and len(urls)==1,'unexpected repository file archive identity')
    basename,directory,expected_hash,prefix=known[k]
    need(name==basename,'unexpected repository file archive basename')
    expected=src/directory
    allowed={prefix+expected.as_posix(),prefix+(src/'buildroot').as_posix()+'/../'+directory}
    need(urls[0] in allowed,'unexpected repository file archive origin')
    archive=safe_file(src,directory+'/'+basename)
    h=hash_declarations(v,name,br,src)
    need(h==expected_hash and file_digest(archive)==expected_hash,'repository source archive differs from reviewed source')
    return {'source':name,'uris':['repo-file:'+directory],'sha256':h}
def verify_materialized(work):
    src=work/'source';meta=json.loads((work/'lock.json').read_text())
    review=json.loads((work/'source-inventory.json').read_text())
    need(digest(canon(review))==meta['source_inventory_sha256'],'source inventory receipt changed')
    expected={name:(mode,h) for name,mode,h in review}
    seen=set()
    for base,dirs,files in os.walk(src,followlinks=False):
        for name in dirs+files:
            p=Path(base)/name
            if p.is_dir() and not p.is_symlink():continue
            rel=p.relative_to(src).as_posix()
            need(rel in expected and rel not in seen,'unreviewed materialized source '+rel)
            mode,h=expected[rel]
            if p.is_symlink():
                need(mode=='120000' and digest(os.readlink(p).encode())==h,'source symlink changed '+rel)
            else:
                need(p.is_file() and mode in ('100644','100755') and
                     stat.S_IMODE(p.stat().st_mode)==(int(mode,8)&0o777) and file_digest(p)==h,
                     'source file/mode changed '+rel)
            seen.add(rel)
    need(seen==set(expected),'materialized source inventory incomplete')
def graph(work):
    verify_materialized(work)
    src=work/'source';br=work/'buildroot';meta=json.loads((work/'lock.json').read_text())
    need(git(br,'rev-parse','HEAD').decode().strip()==BUILDROOT,'Buildroot source mismatch')
    r=rights(src,meta);a=json.loads((work/'show-info.json').read_text())
    plan={};downloads={}
    for k,v in sorted(a.items()):
        need(TOKEN.fullmatch(k),'invalid package identity')
        d=[]
        for x in v.get('downloads',[]):
            name=x['source'];need(TOKEN.fullmatch(name) and name not in ('.','..'),'invalid source archive name')
            urls=x['uris'];need(isinstance(urls,list) and urls,'empty source archive origins')
            sub=v.get('dl_dir');need(isinstance(sub,str) and TOKEN.fullmatch(sub) and sub not in ('.','..'),'invalid download directory')
            if len(urls)==1 and urls[0].startswith('local+'):
                local={'banana-ui':'ui','bananad':'system/bananad'}.get(k)
                need(local is not None and Path(urls[0][6:]).resolve()==(src/local).resolve(),'unexpected local source')
                d.append({'source':name,'uris':['local:'+local],'sha256':None})
            else:
                if any(u.startswith(('file+','file://')) for u in urls):
                    entry=repo_file_download(k,name,sub,urls,v,br,src)
                else:
                    for u in urls:origin(u)
                    entry={'source':name,'uris':urls,'sha256':hash_declarations(v,name,br,src)}
                h=entry['sha256'];key=sub+'/'+name
                need(key not in downloads or downloads[key]==h,'conflicting shared download')
                downloads[key]=h
                d.append(entry)
        q=r['packages'].get(k)
        need(isinstance(q,dict) and q.get('status')=='reviewed' and isinstance(q.get('basis'),str) and q['basis'].strip()
             and isinstance(q.get('obligations'),str) and q['obligations'].strip(),
             'missing human rights review for package '+k)
        plan[k]={'version':v.get('version'),'licenses':v.get('licenses'),'license_files':v.get('license_files',[]),
                 'redistributable':v.get('redistributable'),'dl_dir':v.get('dl_dir'),
                 'dependencies':sorted(v.get('dependencies',[])),'downloads':d}
    need(set(r['packages'])==set(plan),'rights matrix package graph changed')
    need(len(plan)==meta['package_count'] and len(downloads)==meta['download_count'] and
         digest(canon(plan))==meta['download_graph_sha256'],'source graph changed: review and lock again')
    (work/'verified-downloads.json').write_bytes(canon(downloads))
    print('PASS reviewed exact package/source graph',len(plan),len(downloads))
def downloads(work):
    verify_materialized(work)
    dl=work/'dl';rows=json.loads((work/'verified-downloads.json').read_text())
    need(rows,'empty verified download list')
    for name,h in rows.items():
        need(DIGEST.fullmatch(h) and file_digest(safe_file(dl,name))==h,'missing/mismatched fetched archive '+name)
    print('PASS cold source archive SHA256s',len(rows))
def legal(work):
    meta=json.loads((work/'lock.json').read_text())
    for name in ('manifest.csv','host-manifest.csv'):
        need(safe_file(work,'out/legal-info/'+name).stat().st_size>0,'incomplete legal manifest')
    readme=safe_file(work,'out/legal-info/README').read_text()
    log=safe_file(work,'legal-info.log').read_text()
    # Buildroot reports genuine technical limits for local-source packages.
    # Only an exact explicitly reviewed warning set may survive; never
    # suppress or ignore unknown output, and still require human rights review.
    # Buildroot can print ERROR: No hash found and still exit zero from legal-info.
    # Never turn those into an approved warning digest or implicitly waive them.
    errors=[x.strip() for v in (readme,log) for x in v.splitlines() if x.strip().startswith('ERROR:')]
    need(not errors,'unresolved legal-info ERROR diagnostics: '+('; '.join(errors[:8])))
    warnings={k:sorted(x.strip() for x in v.splitlines() if x.strip().startswith('WARNING:'))
              for k,v in (('readme',readme),('log',log))}
    need(digest(canon(warnings))==meta['legal_warnings_sha256'],'new/unreviewed legal-info warnings')
    print('PASS exact reviewed legal-info warning set',len(warnings['readme']),len(warnings['log']))
def rootfs(work):
    verify_materialized(work)
    p=safe_file(work,'out/images/rootfs.squashfs')
    command=['unsquashfs','-cat',str(p),'etc/banana/owner-root-incomplete']
    need(subprocess.check_output(command)==b'duolite-owner-clean-root-not-bootable-v1\n','missing owner-clean marker')
    listing=subprocess.check_output(['unsquashfs','-lln',str(p)],text=True)
    for row in listing.splitlines():
        if 'squashfs-root/' not in row:continue
        name=row.split('squashfs-root/',1)[1].split(' -> ',1)[0]
        need(name not in ('etc/banana/update-enabled','etc/banana/private-ota-enabled','etc/banana/private-ota-identity.json','etc/banana/private-ota-public.pem'),'unexpected OTA marker or owner key profile')
        need(name!='usr/libexec/banana/duolite-ota-feed','private OTA feed in compressed public root')
        need(name!='etc/banana/duolite-ra-vulkan-qualified','unexpected Vulkan runtime admission marker')
        if name in ('lib/firmware','usr/lib/firmware') or name.startswith(('lib/firmware/','usr/lib/firmware/')):
            need(row.startswith('d'),'firmware payload in compressed root')
    print('PASS incomplete owner-clean root only: SHA256',file_digest(p))
if __name__=='__main__':
    try:
        mode=sys.argv[1]
        if mode=='stage' and len(sys.argv)==6:stage(Path(sys.argv[2]),sys.argv[3],sys.argv[4],Path(sys.argv[5]))
        elif mode in ('graph','downloads','legal','rootfs') and len(sys.argv)==3:
            globals()[mode](Path(sys.argv[2]).resolve(strict=True))
        else:raise ValueError('invalid public build gate invocation')
    except (OSError,ValueError,TypeError,KeyError,subprocess.CalledProcessError) as err:
        sys.exit('REFUSED: '+str(err))
