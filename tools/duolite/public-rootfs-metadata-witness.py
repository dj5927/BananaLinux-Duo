#!/usr/bin/env python3
"""Exact public metadata-only witness; no lock, rights, downloads or build."""
import hashlib,json,os,runpy,stat,subprocess,sys
from pathlib import Path
g=runpy.run_path(str(Path(__file__).with_name('public-build-gate.py')))
need=g['need'];digest=g['digest'];canon=g['canon'];git=g['git']
ROOT_REPO='dj5927/BananaLinux-Duo'
def stage(repo,commit,repo_name,work):
    repo=Path(repo).resolve(strict=True);work=Path(work).resolve(strict=True)
    need(repo_name==ROOT_REPO and git(repo,'rev-parse','HEAD').decode().strip()==commit,'wrong exact public checkout')
    cf=subprocess.run(['git','-C',str(repo),'config','--local','--name-only','--get-regexp',r'^(http\..*\.extraheader|credential\..*|url\..*\.insteadof)$'],capture_output=True)
    need(cf.returncode==1,'unsafe local credential config')
    rows={}
    for row in git(repo,'ls-tree','-rz','--full-tree',commit).split(b'\0'):
        if not row:continue
        mt,p=row.split(b'\t',1);mode,kind,oid=mt.decode().split();name=p.decode()
        need(g['path_ok'](name) and name not in rows and kind=='blob' and mode in ('100644','100755','120000'),'unsafe metadata source path')
        need(not name.startswith('ota/') and name!='ota' and (not name.startswith('.github/workflows/') or name in g['WORKFLOW_PATHS']),'private feed or unexpected workflow')
        rows[name]=(mode,oid)
    need(g['WORKFLOW'] in rows and rows[g['WORKFLOW']][0]=='100644','missing metadata rootfs workflow')
    src=work/'source';src.mkdir(mode=0o700)
    inv=[];workflows={}
    proc=subprocess.Popen(['git','-C',str(repo),'cat-file','--batch'],stdin=subprocess.PIPE,stdout=subprocess.PIPE)
    try:
        for name,(mode,oid) in sorted(rows.items()):
            proc.stdin.write((oid+'\n').encode());proc.stdin.flush()
            got,kind,n=proc.stdout.readline().decode().split()
            need(got==oid and kind=='blob','wrong metadata blob identity')
            b=proc.stdout.read(int(n));need(proc.stdout.read(1)==b'\n','truncated metadata blob')
            need(hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()==oid,'wrong metadata blob bytes')
            if name==g['LOCK']:continue
            if name in g['WORKFLOW_PATHS']:
                need(mode=='100644','wrong workflow mode');workflows[name]=digest(b);continue
            dest=src/name;dest.parent.mkdir(parents=True,exist_ok=True)
            need(not dest.exists() and not dest.is_symlink(),'duplicate metadata source')
            if mode=='120000':
                value=b.decode();need(g['link_ok'](name,value),'unsafe metadata source symlink')
                dest.symlink_to(value)
            else:
                with dest.open('xb') as f:f.write(b)
                dest.chmod(int(mode,8)&0o777)
            inv.append([name,mode,digest(b)])
    finally:
        proc.stdin.close();proc.stdout.close();need(proc.wait()==0,'metadata Git blob failure')
    info={'scope':'metadata-only, no build lock or approval','repository':repo_name,'commit':commit,'tree':git(repo,'show','-s','--format=%T',commit).decode().strip(),'source_inventory_sha256':digest(canon(inv)),'source_entry_count':len(inv),'workflow_sha256':workflows}
    (work/'witness-source-inventory.json').write_bytes(canon(inv))
    (work/'witness-source-identity.json').write_bytes(canon(info))
    print('WITNESS_SOURCE '+canon(info).decode())
def verify_source(work):
    info=json.loads((work/'witness-source-identity.json').read_text())
    inv=json.loads((work/'witness-source-inventory.json').read_text())
    need(info.get('scope')=='metadata-only, no build lock or approval' and info.get('repository')==ROOT_REPO and digest(canon(inv))==info.get('source_inventory_sha256') and len(inv)==info.get('source_entry_count'),'metadata receipt mismatch')
    src=work/'source';expected={p:(m,h) for p,m,h in inv};seen=set()
    for base,dirs,files in os.walk(src,followlinks=False):
        for name in dirs+files:
            p=Path(base)/name
            if p.is_dir() and not p.is_symlink():continue
            rel=p.relative_to(src).as_posix();need(rel in expected and rel not in seen,'unexpected metadata source')
            mode,h=expected[rel]
            if p.is_symlink():need(mode=='120000' and digest(os.readlink(p).encode())==h,'metadata symlink changed')
            else:need(p.is_file() and stat.S_IMODE(p.stat().st_mode)==int(mode,8)&0o777 and g['file_digest'](p)==h,'metadata source bytes/mode changed')
            seen.add(rel)
    need(seen==set(expected),'missing metadata source')
    need(not any((src/p).exists() for p in ('.git','.github/workflows','ota',g['LOCK'])),'unsafe metadata source')
    return info
def observe(work):
    work=Path(work).resolve(strict=True)
    info=verify_source(work);src=work/'source';br=work/'buildroot'
    need(git(br,'rev-parse','HEAD').decode().strip()==g['BUILDROOT'],'wrong Buildroot commit')
    a=json.loads((work/'show-info.json').read_text());plan={};archives={}
    for k,v in sorted(a.items()):
        need(g['TOKEN'].fullmatch(k),'bad metadata package')
        dd=[]
        for x in v.get('downloads',[]):
            name=x['source'];urls=x['uris'];sub=v.get('dl_dir')
            need(g['TOKEN'].fullmatch(name) and name not in ('.','..') and isinstance(sub,str) and g['TOKEN'].fullmatch(sub) and sub not in ('.','..'),'bad metadata archive key')
            need(isinstance(urls,list) and urls,'missing metadata origin')
            if len(urls)==1 and urls[0].startswith('local+'):
                local={'banana-ui':'ui','bananad':'system/bananad'}.get(k)
                need(local is not None and Path(urls[0][6:]).resolve()==(src/local).resolve(),'unexpected metadata local source')
                dd.append({'source':name,'uris':['local:'+local],'sha256':None});continue
            if any(u.startswith(('file+','file://')) for u in urls):entry=g['repo_file_download'](k,name,sub,urls,v,br,src)
            else:
                for u in urls:g['origin'](u)
                entry={'source':name,'uris':urls,'sha256':g['hash_declarations'](v,name,br,src)}
            key=sub+'/'+name;h=entry['sha256']
            need(key not in archives or archives[key]==h,'conflicting metadata archive hash')
            archives[key]=h;dd.append(entry)
        plan[k]={'version':v.get('version'),'licenses':v.get('licenses'),'license_files':v.get('license_files',[]),'redistributable':v.get('redistributable'),'dl_dir':v.get('dl_dir'),'dependencies':sorted(v.get('dependencies',[])),'downloads':dd}
        print('WITNESS_PACKAGE '+canon({'package':k,'metadata':plan[k]}).decode())
    need(not any((work/'dl').iterdir()),'metadata witness must not fetch package sources')
    result={**info,'buildroot_commit':g['BUILDROOT'],'download_graph_sha256':digest(canon(plan)),'package_count':len(plan),'download_count':len(archives),'scope':'metadata-only, no rights/build lock'}
    (work/'witness-graph.json').write_bytes(canon(plan))
    print('WITNESS_GRAPH '+canon(result).decode())
if __name__=='__main__':
    try:
        if len(sys.argv)==6 and sys.argv[1]=='stage':stage(*sys.argv[2:])
        elif len(sys.argv)==3 and sys.argv[1]=='graph':observe(sys.argv[2])
        else:raise ValueError('expected metadata-only stage or graph')
    except (ValueError,OSError,subprocess.CalledProcessError) as e:sys.exit('REFUSED: '+str(e))
