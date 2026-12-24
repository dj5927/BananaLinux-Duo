#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-or-later
"""Explicit positive text-only witness for libchdr; never request test audio."""
import concurrent.futures,hashlib,io,json,os,tarfile,urllib.parse,urllib.request,sys
from pathlib import Path,PurePosixPath
manifest=json.loads((Path(__file__).resolve().parent/'libchdr-selected-source-manifest.json').read_text())
assert manifest['commit']=='074ff1614f2a685f2b5a95b0e788bff6297d5680' and manifest['repo']=='devmiyax/libchdr'
assert len(manifest['files'])==273
root=Path(sys.argv[1]).resolve();root.mkdir(parents=True,exist_ok=True)
out=root/'libchdr-selected-source.tar';tmp=root/'.libchdr-selected-source.tar.part'
assert not out.exists() and not tmp.exists()
class SecureRedirect(urllib.request.HTTPRedirectHandler):
 def redirect_request(self,req,fp,code,msg,headers,newurl):
  if urllib.parse.urlparse(newurl).scheme!='https':raise ValueError('non-HTTPS source redirect')
  return super().redirect_request(req,fp,code,msg,headers,newurl)
opener=urllib.request.build_opener(urllib.request.ProxyHandler({}),SecureRedirect)
def fetch(row):
 p=PurePosixPath(row['path']);assert not p.is_absolute() and '..' not in p.parts and p.suffix.lower() not in ('.flac','.wav','.ogg','.mp3','.cue','.bin','.rom')
 url='https://raw.githubusercontent.com/'+manifest['repo']+'/'+manifest['commit']+'/'+urllib.parse.quote(row['path'],safe='/')
 with opener.open(urllib.request.Request(url,headers={'User-Agent':'BananaLinux-source-witness'}),timeout=60) as r:b=r.read()
 assert len(b)==row['size'] and hashlib.sha256(b).hexdigest()==row['sha256'] and hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()==row['blob']
 assert b'\0' not in b
 return row,b
with concurrent.futures.ThreadPoolExecutor(8) as pool:
 rows=list(pool.map(fetch,manifest['files']))
with tmp.open('xb') as f,tarfile.open(fileobj=f,mode='w',format=tarfile.USTAR_FORMAT) as t:
 for x,b in sorted(rows,key=lambda r:r[0]['path']):
  i=tarfile.TarInfo('libchdr-'+manifest['commit']+'/'+x['path']);i.size=len(b);i.mtime=0;i.mode=0o755 if x['mode']=='100755' else 0o644;t.addfile(i,io.BytesIO(b))
assert hashlib.file_digest(tmp.open('rb'),'sha256').hexdigest()==manifest['archive_sha256']
os.replace(tmp,out);print('PASS exact deterministic 273 verified text-only libchdr source files')
