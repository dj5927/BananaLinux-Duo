#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Exact source/legal/compile receipts, never package activation or distribution."""
import argparse,csv,hashlib,json,re,subprocess,sys,urllib.parse,urllib.request
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
ENGINES={'flycast2021-offline':('banana-flycast2021-offline','603814c9f73b773c455d9a497f389d2f93a257fd',49,37,54),
         'pirry-native':('banana-pirry-native','4b7b7721ad9de6039281390762372f364a1f30a6',52,43,76)}
BUILDROOT_COPYING='9755181e27175cb3510b4da8629caa406fb355a19aa8e7d55f06bf8ab33323c4'
WARNINGS={'WARNING: the Buildroot source code has not been saved','WARNING: toolchain-external-bootlin-2025.08-1: cannot save license (TOOLCHAIN_EXTERNAL_BOOTLIN_LICENSE_FILES not defined)'}
EXTRAS={'busybox','host-patchelf','ifupdown-scripts','initscripts','libgbm','urandom-scripts','vulkan-loader'}
def digest(p,alg='sha256'):
    assert p.is_file() and not p.is_symlink(),str(p)
    with p.open('rb') as f:return hashlib.file_digest(f,alg).hexdigest()
def canonical(obj):return json.dumps(obj,sort_keys=True,separators=(',',':')).encode()+b'\n'
def sha_obj(obj):return hashlib.sha256(canonical(obj)).hexdigest()
def safe(root,rel):
    p=Path(rel);assert not p.is_absolute() and '..' not in p.parts and p.parts
    f=root/p;assert not f.is_symlink() and f.resolve().is_relative_to(root.resolve())
    return f
def source_path(dl,key):
    assert len(key.split('/'))==2
    f=safe(dl,key);assert not f.parent.is_symlink();return f
def hash_declarations(g,br,k,n):
    h=set()
    for f in g[k].get('hashes',[]):
        p=Path(f);p=p if p.is_absolute() else br/p
        for line in p.read_text().splitlines():
            q=line.split()
            if len(q)==3 and q[2]==n and q[0] in ('sha256','sha512'):h.add((q[0],q[1]))
    return sorted([list(x) for x in h])
class SecureRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self,req,fp,code,msg,headers,newurl):
        assert urllib.parse.urlparse(newurl).scheme=='https','insecure redirect'
        return super().redirect_request(req,fp,code,msg,headers,newurl)
def https_base(u):
    known={'http+http://xcb.freedesktop.org/dist':'https://xcb.freedesktop.org/dist',
           'http+http://pyyaml.org/download/libyaml':'https://pyyaml.org/download/libyaml',
           'http+http://www.libsdl.org/release':'https://www.libsdl.org/release'}
    u=known.get(u,u)
    if u.startswith('https+https://'):u=u.removeprefix('https+')
    p=urllib.parse.urlparse(u)
    assert p.scheme=='https' and p.hostname and not p.username and not p.password and not p.query and not p.fragment,u
    return u
class Gate:
    def __init__(self,engine):
        self.engine=engine;self.name,self.version,self.pc,self.sc,self.nc=ENGINES[engine]
        self.pkg=ROOT/'buildroot/package'/self.name
        self.locks={n:json.loads((self.pkg/(n+'-lock.json')).read_text()) for n in ('graph','source','notice')}
        self.graph=self.locks['graph'];self.source=self.locks['source'];self.notice=self.locks['notice']
        assert len(self.graph)==self.pc and len(self.source)==self.sc and sum(map(len,self.notice.values()))==self.nc
        self.lock_hash={k:digest(self.pkg/(k+'-lock.json')) for k in self.locks}
        p=self.graph[self.name]
        assert not p['redistributable'] and not p['install_target'] and not p['install_staging'] and not p['install_images']
    def graph_check(self,info,br):
        g=json.loads(info.read_text());seen=set()
        def visit(k):
            if k in seen:return
            seen.add(k)
            for d in g[k]['dependencies']:visit(d)
        visit(self.name);assert set(g)-seen==EXTRAS,sorted(set(g)-seen)
        norm={};sources={};notices={}
        for k in sorted(seen):
            x=g[k]
            norm[k]={q:x.get(q) for q in ('type','version','licenses','license_files','redistributable','virtual','install_target','install_staging','install_images')}
            norm[k]['dependencies']=sorted(x['dependencies'])
            norm[k]['downloads']=sorted([{'source':d['source'],'uris':sorted(d['uris'])} for d in x.get('downloads',[])],key=lambda q:q['source'])
            for d in x.get('downloads',[]):
                n=d['source'];key=x['dl_dir']+'/'+n;h=hash_declarations(g,br,k,n);assert h,(k,n)
                row={'source':n,'dl_dir':x['dl_dir'],'hashes':h,'uris':sorted(d['uris']),'packages':[k]}
                if key in sources:
                    p=sources[key];assert p['hashes']==h and p['uris']==row['uris'];p['packages'].append(k)
                else:sources[key]=row
            for n in x.get('license_files') or []:
                h=hash_declarations(g,br,k,n);assert h,(k,n)
                notices.setdefault(k,{})[n]=h
        assert norm==self.graph,'recursive package graph changed'
        assert sources==self.source,'source archive declarations changed'
        assert notices==self.notice,'notice declarations changed'
        print(f'PASS {self.engine} exact graph {self.pc}, archives {self.sc}, notices {self.nc}')
        return g
    def fetch(self,dl):
        assert dl.is_dir() and not list(dl.iterdir()),'cold empty source cache required'
        opener=urllib.request.build_opener(urllib.request.ProxyHandler({}),SecureRedirect)
        for key,row in sorted(self.source.items()):
            f=source_path(dl,key);f.parent.mkdir(parents=True,exist_ok=True)
            tmp=f.with_suffix(f.suffix+'.part');errors=[]
            for uri in row['uris']:
                url=https_base(uri)+'/'+urllib.parse.quote(row['source'],safe='')
                try:
                    req=urllib.request.Request(url,headers={'User-Agent':'BananaLinux-DC-Saturn-source-witness'})
                    with opener.open(req,timeout=120) as r,tmp.open('xb') as out:
                        total=0
                        while b:=r.read(1024*1024):
                            total+=len(b);assert total<=1024**3,'source too large';out.write(b)
                    for a,h in row['hashes']:assert digest(tmp,a)==h,key
                    tmp.replace(f);print('verified',key,flush=True);break
                except (OSError,ValueError,AssertionError) as e:
                    errors.append(type(e).__name__);tmp.unlink(missing_ok=True)
            else:raise RuntimeError('all pinned HTTPS sources failed: '+key+str(errors))
        if self.engine=='pirry-native':
            subprocess.run([sys.executable,'-B',str(self.pkg/'rebuild-libchdr-selected.py'),str(dl/self.name)],check=True)
        self.verify_sources(dl)
    def verify_sources(self,dl):
        result={}
        for key,row in self.source.items():
            f=source_path(dl,key)
            for a,h in row['hashes']:assert digest(f,a)==h,key
            result[key]={'sha256':digest(f),'bytes':f.stat().st_size}
        if self.engine=='pirry-native':
            m=json.loads((self.pkg/'libchdr-selected-source-manifest.json').read_text())
            key=self.name+'/libchdr-selected-source.tar';f=source_path(dl,key)
            assert digest(f)==m['archive_sha256'];result[key]={'sha256':digest(f),'bytes':f.stat().st_size}
        print('PASS exact archive bytes',len(result))
        return result
    def source_stage(self,stage):
        if self.engine=='flycast2021-offline':
            a=stage/'banana-source-selection.json';b=self.pkg/'selected-source-lock.json'
            assert json.loads(a.read_text())==json.loads(b.read_text())
            assert 'if (banana_compile_only)' in (stage/'core/libretro/libretro.cpp').read_text()
            assert not any((stage/x).exists() for x in ('core/hw/modem/modem_regs.h','core/hw/naomi/naomi_roms_eeprom.h','WorkDir'))
            assert not (stage/'flycast_libretro.so').exists()
        else:
            a=stage/'banana-pirry-source-selection.json';b=self.pkg/'pirry-source-lock.json'
            assert json.loads(a.read_text())==json.loads(b.read_text())
            assert 'if (banana_compile_only) return 78;' in (stage/'yabause/src/retro_arena/main.cpp').read_text()
            assert not any(p.is_file() for p in stage.rglob('*.ttf'))
            assert not any(p.is_file() for p in stage.rglob('nanogui_resources.cpp'))
            assert not (stage/'banana-build').exists()
        assert not (stage/'.stamp_built').exists()
        return digest(a)
    def manifest_rows(self,base,name):
        with (base/name).open(newline='') as f:r=list(csv.reader(f))
        assert r[0]==['PACKAGE','VERSION','LICENSE','LICENSE FILES','SOURCE ARCHIVE','SOURCE SITE','DEPENDENCIES WITH LICENSES']
        assert all(len(x) in (6,7) for x in r[1:]) and len({x[0] for x in r[1:]})==len(r)-1
        return {x[0]:x for x in r[1:]}
    def deps(self,k):
        desc=set()
        def visit(n):
            for d in self.graph[n]['dependencies']:
                if d not in desc:desc.add(d);visit(d)
        visit(k)
        return ' '.join(f'{d} [{self.graph[d]["licenses"]}]' for d in sorted(desc) if not self.graph[d]['virtual'] and (self.graph[k]['type']=='host' or self.graph[d]['type']!='host'))
    def legal(self,base,g):
        manifests={t:self.manifest_rows(base,f) for t,f in (('target','manifest.csv'),('host','host-manifest.csv'))}
        copied={};rows={}
        for k,v in self.graph.items():
            if not v['downloads']:continue
            host=v['type']=='host';n=k.removeprefix('host-');row=manifests[v['type']].pop(n)
            primary={self.name:self.name+'-'+self.version+'.tar.gz','host-gettext-tiny':'gettext-tiny-0.3.2.tar.gz'}
            chosen=[d for d in g[k]['downloads'] if k not in primary or d['source']==primary[k]]
            assert len(chosen)==1,(k,chosen)
            d=chosen[0];sites=[re.sub(r'^(?:https|http)\+','',u) for u in d['uris']]
            want=[n,v['version'],v['licenses'].replace(' ,',','),' '.join(v['license_files'] or []),d['source']]
            assert row[:5]==want and row[5] in sites,(k,row[:6],want,sites)
            assert len(row)==7 and row[6]==self.deps(k),(k,row[-1],self.deps(k))
            rows[k]=row
            for notice,hashes in self.notice.get(k,{}).items():
                rel=f'{"host-" if host else ""}licenses/{n}-{v["version"]}/{notice}'
                p=safe(base,rel)
                for alg,h in hashes:assert digest(p,alg)==h,(k,notice,alg)
                copied[rel]={'sha256':digest(p),'bytes':p.stat().st_size}
        assert len(copied)==self.nc
        row=manifests['host'].pop('buildroot');assert row[:6]==['buildroot','2026.02.3','GPL-2.0+','COPYING','not saved','not saved']
        assert not any(manifests.values()),manifests
        rows['buildroot']=row;rel='host-licenses/buildroot/COPYING'
        p=safe(base,rel);assert digest(p)==BUILDROOT_COPYING
        copied[rel]={'sha256':digest(p),'bytes':p.stat().st_size}
        actual={p.relative_to(base).as_posix() for folder in ('licenses','host-licenses') for p in (base/folder).rglob('*') if p.is_file()}
        assert actual==set(copied),(actual-set(copied),set(copied)-actual)
        warnings=set((base/'.warnings').read_text().splitlines());assert warnings==WARNINGS,warnings
        assert not (base/'sources'/f'{self.name}-{self.version}').exists()
        print('PASS exact legal manifests',len(rows),'and notice bytes',len(copied),'scoped warnings',len(warnings))
        return {'rows_sha256':sha_obj(rows),'manifest_rows':len(rows),'copied_notice_sha256':copied,'warnings':sorted(warnings)}
    def receipt(self,work,info,br,commit,tree,destination):
        g=self.graph_check(info,br);archives=self.verify_sources(work/'dl')
        stage=work/'out/build'/f'{self.name}-{self.version}'
        source_selection=self.source_stage(stage)
        legal=self.legal(work/'out/legal-info',g)
        receipt={'schema':'banana-dc-saturn-legal-v1','engine':self.engine,'commit':commit,'tree':tree,'locks':self.lock_hash,'graph_packages':self.pc,'archives':archives,'source_selection_sha256':source_selection,'legal':legal,'scope':'source/legal build-only, no redistribution clearance'}
        destination.write_bytes(canonical(receipt))
        print('LEGAL RECEIPT',digest(destination))
    def compile_receipt(self,work,legal,readelf,out):
        receipt=json.loads(legal.read_text());assert receipt['engine']==self.engine and receipt['locks']==self.lock_hash
        stage=work/'out/build'/f'{self.name}-{self.version}'
        if self.engine=='flycast2021-offline':f=stage/'flycast_libretro.so';verifier='verify-build.py'
        else:f=stage/'banana-build/src/retro_arena/yabasanshiro';verifier='verify-build.py'
        subprocess.run([sys.executable,'-B',str(self.pkg/verifier),str(stage),str(readelf)],check=True)
        d=subprocess.check_output([str(readelf),'-dW',str(f)],text=True)
        h=subprocess.check_output([str(readelf),'-hW',str(f)],text=True)
        assert re.search(r'Machine:\s+AArch64',h) and not re.search(r'RPATH|RUNPATH',d)
        needed=sorted(re.findall(r'\(NEEDED\).*?\[(.*?)\]',d))
        result={'schema':'banana-dc-saturn-compile-v1','engine':self.engine,'commit':receipt['commit'],'tree':receipt['tree'],'legal_receipt_sha256':digest(legal),'elf':{'name':f.name,'bytes':f.stat().st_size,'sha256':digest(f),'machine':'AArch64','needed':needed,'rpath':False},'scope':'actual build-only ELF receipt; no deliverable binary or runtime admission'}
        if self.engine=='flycast2021-offline':result['used_source_sha256']=digest(stage/'banana-used-source.sha256');result['objects']=len(list(stage.rglob('*.o')))
        else:result['native_dynarec_sha256']=digest(next((stage/'banana-build').rglob('dynalib_arm64.s.o')));result['host_generator_machine']='x86-64'
        out.write_bytes(canonical(result));print('COMPILE RECEIPT',digest(out))
def main():
    a=argparse.ArgumentParser(description=__doc__);a.add_argument('engine',choices=ENGINES)
    a.add_argument('phase',choices=('graph','fetch','verify','receipt','compile-receipt'))
    a.add_argument('paths',nargs='+',type=Path);a.add_argument('--commit');a.add_argument('--tree')
    x=a.parse_args();gate=Gate(x.engine);p=x.paths
    if x.phase=='graph':gate.graph_check(*p)
    elif x.phase=='fetch':gate.fetch(*p)
    elif x.phase=='verify':gate.verify_sources(*p)
    elif x.phase=='receipt':
        assert len(p)==4 and re.fullmatch('[0-9a-f]{40}',x.commit or '') and re.fullmatch('[0-9a-f]{40}',x.tree or '')
        gate.receipt(*p[:3],x.commit,x.tree,p[3])
    else:gate.compile_receipt(*p)
if __name__=='__main__':main()
