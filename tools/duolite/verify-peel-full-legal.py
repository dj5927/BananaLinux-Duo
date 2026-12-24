#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Verify all declared legal-info rows and notice bytes, not distribution clearance."""
import argparse,csv,hashlib,json,re
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
PKG=ROOT/'buildroot/package/banana-peel-native'
LOCK=json.loads((PKG/'notice-lock.json').read_text())
GRAPH=json.loads((PKG/'graph-lock.json').read_text())
BUILDROOT_COPYING='9755181e27175cb3510b4da8629caa406fb355a19aa8e7d55f06bf8ab33323c4'
assert len(GRAPH)==58 and sum(map(len,LOCK.values()))==97
def digest(p,alg):
    assert p.is_file() and not p.is_symlink(),str(p)
    with p.open('rb') as f:return hashlib.file_digest(f,alg).hexdigest()
def safe(root,rel):
    rel=Path(rel)
    assert not rel.is_absolute() and '..' not in rel.parts
    p=root/rel
    assert not p.is_symlink() and p.resolve().is_relative_to(root.resolve())
    return p
def declared(g,br,k,n):
    hashes=[]
    for filename in g[k]['hashes']:
        f=Path(filename);f=f if f.is_absolute() else br/f
        for line in f.read_text().splitlines():
            r=line.split()
            if len(r)==3 and r[2]==n and r[0] in ('sha256','sha512'):hashes.append(r[:2])
    return sorted(hashes)
def rows(base,name):
    with (base/name).open(newline='') as f:r=list(csv.reader(f))
    assert r[0]==['PACKAGE','VERSION','LICENSE','LICENSE FILES','SOURCE ARCHIVE','SOURCE SITE','DEPENDENCIES WITH LICENSES']
    assert all(len(x) in (6,7) for x in r[1:])
    assert len({x[0] for x in r[1:]})==len(r)-1
    return {x[0]:x for x in r[1:]}
def source_pair(k,downloads):
    primary={'banana-peel-native':'Peel-3DS-v0.2.10-source.tar.gz','host-gettext-tiny':'gettext-tiny-0.3.2.tar.gz'}
    select=[x for x in downloads if k not in primary or x['source']==primary[k]]
    assert len(select)==1
    row=select[0]
    return row['source'],[re.sub(r'^(?:https|http)\+','',uri) for uri in row['uris']]
def deps(k):
    descendants=set()
    def visit(n):
        for d in GRAPH[n]['dependencies']:
            if d not in descendants:descendants.add(d);visit(d)
    visit(k)
    return ' '.join(f'{d} [{GRAPH[d]["licenses"]}]' for d in sorted(descendants)
                    if not GRAPH[d]['virtual'] and (GRAPH[k]['type']=='host' or GRAPH[d]['type']!='host'))
def main():
    a=argparse.ArgumentParser(description=__doc__)
    a.add_argument('show_info',type=Path);a.add_argument('buildroot',type=Path);a.add_argument('legal_dir',type=Path)
    x=a.parse_args();g=json.loads(x.show_info.read_text());base=x.legal_dir
    manifests={t:rows(base,fn) for t,fn in (('target','manifest.csv'),('host','host-manifest.csv'))}
    copied=set();manifest_count=0
    for k,v in GRAPH.items():
        if not v['downloads']:continue
        host=v['type']=='host';n=k.removeprefix('host-');row=manifests[v['type']].pop(n);archive,sites=source_pair(k,g[k]['downloads'])
        expected=[n,v['version'],v['licenses'].replace(' ,',','),' '.join(v['license_files'] or []),archive]
        assert row[:5]==expected,(k,row[:5],expected)
        assert row[5] in sites,(k,row[5],sites)
        assert len(row)==7 and row[6]==deps(k),(k,row[6],deps(k))
        manifest_count+=1
        for notice,hashes in LOCK.get(k,{}).items():
            assert hashes==declared(g,x.buildroot,k,notice),(k,notice)
            rel=f'{"host-" if host else ""}licenses/{n}-{v["version"]}/{notice}'
            p=safe(base,rel)
            for alg,sha in hashes:assert digest(p,alg)==sha,(k,notice,alg)
            copied.add(rel)
    assert manifest_count==46 and len(copied)==97
    buildrow=manifests['host'].pop('buildroot')
    assert buildrow[:6]==['buildroot','2026.02.3','GPL-2.0+','COPYING','not saved','not saved'],buildrow
    assert all(not x for x in manifests.values()),manifests
    rel='host-licenses/buildroot/COPYING'
    assert digest(safe(base,rel),'sha256')==BUILDROOT_COPYING
    copied.add(rel)
    actual={p.relative_to(base).as_posix() for folder in ('licenses','host-licenses') for p in (base/folder).rglob('*') if p.is_file()}
    assert actual==copied,(actual-copied,copied-actual)
    warnings=set((base/'.warnings').read_text().splitlines())
    expected={'WARNING: the Buildroot source code has not been saved','WARNING: toolchain-external-bootlin-2025.08-1: cannot save license (TOOLCHAIN_EXTERNAL_BOOTLIN_LICENSE_FILES not defined)'}
    assert warnings==expected,warnings
    assert not (base/'sources/banana-peel-native-0.3.1-duolite.2').exists()
    print('PASS exact legal manifests 46 source packages + Buildroot; 97 pinned notices + Buildroot COPYING')
    for warning in sorted(warnings):print(warning)
    print('COMPILE-ONLY rights boundary: toolchain notices and mixed vendor/withheld data not distribution-cleared')
if __name__=='__main__': main()
