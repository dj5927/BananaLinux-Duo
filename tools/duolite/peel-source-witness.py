#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Pin every actual recursive Buildroot download and verify bytes.
No credentials, firmware installation, source-script execution or artifact upload.
"""
import argparse,hashlib,json,os,re,urllib.parse,urllib.request
from pathlib import Path
PKG=Path(__file__).resolve().parents[2]/'buildroot/package/banana-peel-native'
LOCK=json.loads((PKG/'source-lock.json').read_text())
assert len(LOCK)==51
def verify_graph(info,br):
    g=json.loads(info.read_text());found={}
    packages=json.loads((PKG/'graph-lock.json').read_text())
    for k in packages:
        x=g[k]
        for d in x.get('downloads',[]):
            name=d['source'];hashes=set()
            for filename in x.get('hashes',[]):
                p=Path(filename);p=p if p.is_absolute() else br/p
                for line in p.read_text().splitlines():
                    q=line.split()
                    if len(q)==3 and q[2]==name and q[0] in ('sha256','sha512'):hashes.add((q[0],q[1]))
            key=x['dl_dir']+'/'+name
            row={'source':name,'dl_dir':x['dl_dir'],'hashes':sorted([list(h) for h in hashes]),
                 'uris':sorted(d['uris']),'packages':[k]}
            if key in found:
                prev=found[key]
                if prev['hashes']!=row['hashes'] or prev['uris']!=row['uris']:
                    raise ValueError('Conflicting download declarations')
                prev['packages'].append(k)
            else:found[key]=row
    for x in found.values():x['packages'].sort()
    if found!=LOCK:raise ValueError('Actual archive hash declaration graph changed')
    print('PASS 51 exact archive declarations, no unhashed download')
def path_for(root,key):
    parts=key.split('/')
    if len(parts)!=2 or any(p in ('','.','..') for p in parts):raise ValueError('Unsafe download cache key')
    f=root.joinpath(*parts)
    if any(p.is_symlink() for p in (root,f.parent,f)):raise ValueError('Unexpected symlink')
    return f
def check(f,expected):
    if not f.is_file() or f.is_symlink():raise ValueError('Missing regular archive '+f.name)
    for alg,want in expected:
        if hashlib.file_digest(f.open('rb'),alg).hexdigest()!=want:raise ValueError('Archive digest mismatch '+f.name)
def verify_dl(dl):
    for key,row in LOCK.items():check(path_for(dl,key),row['hashes'])
    print('PASS 51 exact cold source cache digests')
class NoDowngrade(urllib.request.HTTPRedirectHandler):
    def redirect_request(self,req,fp,code,msg,headers,newurl):
        if urllib.parse.urlparse(newurl).scheme!='https':raise ValueError('Non-HTTPS redirect')
        return super().redirect_request(req,fp,code,msg,headers,newurl)
def https_base(uri):
    # Only the two known Buildroot legacy URI declarations are normalized.
    legacy={
      'http+http://pyyaml.org/download/libyaml':'https://pyyaml.org/download/libyaml',
      'http+http://xcb.freedesktop.org/dist':'https://xcb.freedesktop.org/dist'}
    if uri in legacy:return legacy[uri]
    if uri.startswith('https+https://'):uri=uri[len('https+'):]
    if not uri.startswith('https://'):raise ValueError('Unexpected transport')
    u=urllib.parse.urlparse(uri)
    if u.username or u.password or not u.hostname or u.query or u.fragment:raise ValueError('Unexpected URL form')
    return uri
def fetch(dl):
    if not dl.is_dir() or list(dl.iterdir()):raise ValueError('Cold empty cache required')
    opener=urllib.request.build_opener(urllib.request.ProxyHandler({}),NoDowngrade)
    for key,row in sorted(LOCK.items()):
        f=path_for(dl,key);f.parent.mkdir(parents=True,exist_ok=True)
        errors=[]
        for base in row['uris']:
            url=https_base(base)+'/'+urllib.parse.quote(row['source'],safe='')
            tmp=f.with_suffix(f.suffix+'.part')
            try:
                req=urllib.request.Request(url,headers={'User-Agent':'BananaLinux-Peel-Source-Witness'})
                with opener.open(req,timeout=120) as response,tmp.open('xb') as out:
                    total=0
                    while b:=response.read(1024*1024):
                        total+=len(b)
                        if total>1024**3:raise ValueError('Source size limit')
                        out.write(b)
                check(tmp,row['hashes']);os.replace(tmp,f)
                print('verified',key,flush=True);break
            except (OSError,ValueError) as e:
                errors.append(type(e).__name__);tmp.unlink(missing_ok=True)
        else:raise RuntimeError('All pinned HTTPS locations failed: '+key+' '+str(errors))
    verify_dl(dl)
a=argparse.ArgumentParser(description=__doc__);a.add_argument('phase',choices=('graph','fetch','verify'))
a.add_argument('path',type=Path);a.add_argument('--buildroot',type=Path)
x=a.parse_args()
if x.phase=='graph':
    if x.buildroot is None:raise SystemExit('buildroot root required')
    verify_graph(x.path,x.buildroot)
elif x.phase=='fetch':fetch(x.path)
else:verify_dl(x.path)
