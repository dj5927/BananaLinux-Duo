#!/usr/bin/python3
"""Private Duo Lite single-top BananaFront test admission and disposable-save scope.

The immutable manifest is written only by a separately reviewed private image
composer. This helper never issues qualification markers or changes stock saves.
"""
import argparse, hashlib, json, os, re, stat, sys
from pathlib import Path
import importlib.util

spec=importlib.util.spec_from_file_location('raw',Path(__file__).resolve().with_name('raw-console-saves.py'))
raw=importlib.util.module_from_spec(spec);spec.loader.exec_module(raw)
FORMAT='duolite-owner-bf-test-v1'
SCOPE='owner-local noncommercial single-top software test only; no physical qualification, OTA or redistribution'
MARK='etc/banana/duolite-owner-bf-test.json'
OWNER='etc/banana/owner-local-test-only'
OWNER_BYTES=b'duolite-owner-local-sd-test-not-ota-v1.0\n'
CORE_PREFIX='/usr/lib/libretro/'
PCE_NOTICES={
    'COPYING':'a6996dcf0c334281f734560926e079b2dbbd5b78e81c0ca00a413ec01e1cd2fb',
    'LIBCHDR-LICENSE':'e3989a7aee74a91b8cdbdfe204a6b8d03288863ec7533a21c51f1a987ba73539',
    'LZMA-LICENSE':'06721414a6decad6d6677feb470f01f47126e154d895d85bc1e17628697715e5',
    'TREMOR-COPYING':'d2ab5758336489da61c12cc5bb757da5339c4ae9001f9bb0562b4370249af814',
    'ZSTD-LICENSE':'7055266497633c9025b777c78eb7235af13922117480ed5c674677adc381c9d8',
}
FBNEO_NOTICES={
    'usr/share/licenses/fbneo/license.txt':'96fca694dfe45cd8cc5cb68ab2c6e10efa1ec3d6d1660205a8be30d5dbce81ab',
    'usr/share/licenses/fbneo/LICENSE.md':'70411cebf1c000ba6fe9e27a62e96691c8b6cc84665dffe6d85edb4a5a07a917',
    'usr/share/licenses/fbneo/ymfm_LICENSE.txt':'2d2e9213c170a9866c616fa85b6da993a6724e10befc61f468ed9bfb84c4691c',
    'usr/share/banana/fbneo/hiscore.dat':'deca028a77b42b6014b0d0ca2fa21eeb17f9122edb8fa800ebad230552771bae',
}
PINS={
    'mednafen_pce_fast':('2e08e70fdb558ad865b738d48ffab5b03c4716e7','38d761d9fc71d87bbfe21d4599365910d34f9556fe836b3590418aba38e908ef',
        {'usr/share/licenses/duolite-portable/mednafen_pce_fast/'+p:h for p,h in PCE_NOTICES.items()}),
    'fbneo':('156ce7fea73a10b0baa808007e221856c7d36fc5','f880bbe78e3836a8df4997fadbe68ccbb7f8dfd25bb5d8c88b2e75e5aae11603',FBNEO_NOTICES),
}
SYSTEMS={
    'pcengine':('mednafen_pce_fast','Beetle PCE Fast',{'.pce'}),
    'pcenginecd':('mednafen_pce_fast','Beetle PCE Fast',{'.cue','.ccd','.chd','.toc','.m3u','.iso'}),
    'fbneo':('fbneo','FinalBurn Neo',{'.zip','.7z'}),
}
def need(ok,msg):
    if not ok: raise ValueError(msg)
def sha(p):
    with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def hashstr(v):return isinstance(v,str) and re.fullmatch('[0-9a-f]{64}',v) is not None
def regular(p,owner,mode,limit):
    raw.ensure_path(p,stat.S_ISREG);s=p.lstat()
    need(stat.S_IMODE(s.st_mode)==mode and s.st_uid==owner and s.st_gid==owner and 0<s.st_size<=limit,'wrong immutable test file: '+str(p))
    return p
def expected_marker(core_rows,frontend):
    return {'format':FORMAT,'scope':SCOPE,'cores':core_rows,'frontend':frontend,
            'owner_physical_test_approved':True,'physical_runtime_qualified':False,'ota_enabled':False,'public_distribution_approved':False}
def verify_marker(root,system,core,owner=0,verify_payload=True):
    """Byte/identity checks; caller independently requires actual immutable root."""
    need(root.is_absolute() and root.resolve(strict=True)==root,'noncanonical root')
    need(system in SYSTEMS and core==CORE_PREFIX+SYSTEMS[system][0]+'_libretro.so','unapproved private BF core/system')
    need(regular(root/'etc/banana/board',owner,0o644,64).read_bytes()==b'duolite\n' and
         regular(root/'etc/banana/update-family',owner,0o644,64).read_bytes()==b'duolite-rgds-v1\n','wrong private BF board/family')
    need(not os.path.lexists(root/'etc/banana/update-enabled') and not os.path.lexists(root/'etc/banana/owner-root-incomplete'),'owner test only; no OTA or incomplete root')
    need(regular(root/OWNER,owner,0o644,128).read_bytes()==OWNER_BYTES,'missing private removable SD marker')
    def unique(items):
        out={}
        for k,v in items:
            need(k not in out,'duplicate private BF manifest key');out[k]=v
        return out
    m=json.loads(regular(root/MARK,owner,0o644,16384).read_bytes(),object_pairs_hook=unique)
    need(type(m)is dict and type(m.get('cores'))is dict and 0<len(m['cores'])<=len(PINS) and set(m['cores'])<=set(PINS),'invalid private BF core manifest')
    expected=expected_marker(m['cores'],m.get('frontend'))
    need(m==expected and all(m[k] is v for k,v in expected.items() if type(v)is bool),'invalid private BF scope/flags')
    def payload(row,path,permission,limit,fields):
        need(type(row)is dict and set(row)==fields and hashstr(row['sha256']) and type(row['bytes'])is int and 0<row['bytes']<=limit,'invalid private BF payload row')
        p=regular(root/path,owner,permission,limit)
        need(p.stat().st_size==row['bytes'] and (not verify_payload or sha(p)==row['sha256']),'private BF payload digest differs: '+path)
    payload(m['frontend'],'usr/bin/bananafront',0o755,128<<20,{'bytes','sha256'})
    name=SYSTEMS[system][0];need(name in m['cores'],'private BF test core not admitted')
    row=m['cores'][name];pin,archive,notices=PINS[name]
    need(type(row)is dict and row.get('source_commit')==pin and row.get('archive_sha256')==archive,'private BF source/archive pin differs')
    payload(row,core.lstrip('/'),0o644,128<<20,{'bytes','sha256','source_commit','archive_sha256'})
    for path,h in notices.items():
        p=regular(root/path,owner,0o644,8<<20)
        need(not verify_payload or sha(p)==h,'private BF notice differs: '+path)
    return name
def safe_dir(path,create):
    for p in (*reversed(path.parents),path):
        try:s=p.lstat()
        except FileNotFoundError:
            if not create:continue
            p.mkdir(mode=0o700);s=p.lstat()
        need(stat.S_ISDIR(s.st_mode),'unsafe private BF directory: '+str(p))
def existing_tree(path):
    if not path.exists():return
    count=0
    for d,dirs,files in os.walk(path,followlinks=False):
        for name in dirs+files:
            p=Path(d)/name;st=p.lstat();count+=1
            need(count<=4096 and (stat.S_ISDIR(st.st_mode) if name in dirs else stat.S_ISREG(st.st_mode) and st.st_nlink==1),'unsafe private BF test data: '+str(p))
def test_scope(data,system,core,rom,create=False,root=Path('/'),overrides=()):
    name,core_title,exts=SYSTEMS[system]
    need(core==CORE_PREFIX+name+'_libretro.so','unexpected test core')
    need(not raw.paired(data),'private BF test requires local unpaired data')
    shelf=data/'roms'/system
    need(rom.is_absolute() and '..' not in rom.parts and rom.is_relative_to(shelf) and rom.suffix.lower() in exts and rom.stem not in ('','.','..'),'private BF test requires supported local ROM on its own shelf')
    raw.ensure_path(rom,stat.S_ISREG)
    need(rom.stat().st_size>0 and (system!='fbneo' or len(os.fsencode(str(rom)))<200),'empty or too long private BF ROM')
    if rom.suffix.lower()=='.iso':need((root/'usr/share/banana/duolite/pce-cd-iso').read_bytes()==b'mednafen_pce_fast:mode1-2048:v1\n','unqualified PCE CD ISO')
    key=hashlib.sha256(os.fsencode(rom.relative_to(shelf))).hexdigest()
    save=data/'saves'/system/'bananafront-owner-test'/name/key
    states=data/'states'/system/'bananafront-owner-test'/name/key
    bios=data/'bios/bananafront-owner-test/fbneo'/key if system=='fbneo' else None
    for p in (save,states,*([bios] if bios else [])):
        safe_dir(p,False);existing_tree(p)
    # Never follow private launch profile aliases or accept config includes.
    # Explicit test save/state CLI paths remain isolated from prior RA paths.
    for candidate in overrides:
        if not candidate:continue
        pending=[Path(candidate)];count=0
        while pending:
            p=pending.pop();s=p.lstat();count+=1
            need(count<=4096,'too many private BF test overrides')
            if stat.S_ISDIR(s.st_mode):raw.ensure_path(p,stat.S_ISDIR);pending.extend(p.iterdir());continue
            raw.ensure_path(p,stat.S_ISREG)
            if p.suffix in ('.cfg','.opt'):
                need(not re.search(rb'(?m)^\s*#include\b',raw.read_small(p)),'private BF override include is not admitted')
    if bios:
        hi=bios/'fbneo/hiscore.dat';safe_dir(hi.parent,False)
        if os.path.lexists(hi):
            raw.ensure_path(hi,stat.S_ISREG);need(sha(hi)==FBNEO_NOTICES['usr/share/banana/fbneo/hiscore.dat'],'existing private FBNeo hiscore differs; preserve it')
    if create:
        for p in (save,states,*([bios] if bios else [])):safe_dir(p,True);existing_tree(p)
        if bios:
            safe_dir(hi.parent,True)
            if not os.path.lexists(hi):
                with hi.open('xb') as f:f.write((root/'usr/share/banana/fbneo/hiscore.dat').read_bytes())
    return save,states,bios
def launch_process(pid):
    need(type(pid)is int and pid>=2,'invalid private BF launch pid')
    def info(n):
        fields=(Path('/proc')/str(n)/'stat').read_text().rsplit(')',1)[1].split()
        return int(fields[1]),int(fields[19])
    current=os.getpid()
    for _ in range(12):
        parent,start=info(current)
        if current==pid:return {'pid':pid,'starttime':start}
        if parent<2 or parent==current:break
        current=parent
    raise ValueError('private BF receipt not from current launch ancestry')

def immutable_snapshot(root,system,core):
    # Same actual immutable root, not a writable bind mount or /data provider.
    need(system in SYSTEMS and core==CORE_PREFIX+SYSTEMS[system][0]+"_libretro.so","wrong scoped BF snapshot core/system")
    need(os.statvfs(root).f_flag&os.ST_RDONLY,'private BF test needs read-only root')
    paths={MARK,OWNER,'etc/banana/board','etc/banana/update-family','usr/bin/bananafront',core.lstrip('/')}
    paths.update(PINS[SYSTEMS[system][0]][2])
    root_stat=root.stat();out={}
    for name in sorted(paths):
        p=root/name;st=p.lstat()
        need(p.resolve(strict=True)==p and stat.S_ISREG(st.st_mode) and st.st_uid==0 and st.st_gid==0 and
             st.st_dev==root_stat.st_dev and os.statvfs(p).f_flag&os.ST_RDONLY,'private BF payload not immutable sealed filesystem: '+name)
        out[name]={'dev':st.st_dev,'ino':st.st_ino,'bytes':st.st_size,'mode':stat.S_IMODE(st.st_mode),
                   'mtime_ns':st.st_mtime_ns,'ctime_ns':st.st_ctime_ns}
    return {'root_dev':root_stat.st_dev,'root_ino':root_stat.st_ino,'marker_sha256':sha(root/MARK),'paths':out}

def proof_path(path):
    need(path and path.is_absolute() and re.fullmatch(r'/run/banana/bf-proof-[A-Za-z0-9_-]{6,20}/verified.json',str(path)),
         'invalid private BF receipt location')
    need(path.parent.resolve(strict=True)==path.parent,'private BF receipt directory alias')
    d=path.parent.lstat()
    need(stat.S_ISDIR(d.st_mode) and d.st_uid==0 and d.st_gid==0 and stat.S_IMODE(d.st_mode)==0o700,'unsafe private BF receipt directory')
    return path

def proof_record(root,system,core,rom,pid,snapshot):
    return {'format':'duolite-private-bf-one-launch-proof-v1','launch':launch_process(pid),
            'system':system,'core':core,'rom':str(rom),'immutable':snapshot}

def write_proof(path,record):
    path=proof_path(path)
    fd=os.open(path,os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW|os.O_CLOEXEC,0o600)
    with os.fdopen(fd,'w') as f:json.dump(record,f,sort_keys=True,separators=(',',':'))

def consume_proof(path,expected):
    path=proof_path(path)
    fd=os.open(path,os.O_RDONLY|os.O_NOFOLLOW|os.O_CLOEXEC|os.O_NONBLOCK)
    with os.fdopen(fd,'rb') as f:
        st=os.fstat(f.fileno())
        need(stat.S_ISREG(st.st_mode) and stat.S_IMODE(st.st_mode)==0o600 and st.st_uid==0 and st.st_gid==0 and st.st_nlink==1 and
             0<st.st_size<=16384,'unsafe or stale private BF receipt')
        def unique(items):
            out={}
            for k,v in items:
                need(k not in out,'duplicate private BF receipt field');out[k]=v
            return out
        raw=f.read(16385);rec=json.loads(raw,object_pairs_hook=unique)
        need(type(rec)is dict and raw==json.dumps(expected,sort_keys=True,separators=(',',':')).encode() and rec==expected,'private BF receipt identity changed or belongs to another launch')
        live=path.lstat();need((live.st_dev,live.st_ino)==(st.st_dev,st.st_ino),'replaced private BF receipt')
    path.unlink();path.parent.rmdir()

def main():
    p=argparse.ArgumentParser();p.add_argument('action',choices=('marker','probe','scope'));p.add_argument('--system',required=True);p.add_argument('--core',required=True);p.add_argument('--rom',type=Path);p.add_argument('--override',action='append',default=[])
    p.add_argument('--receipt',type=Path);p.add_argument('--owner-pid',type=int)
    a=p.parse_args();root=Path('/')
    try:
        need(os.statvfs(root).f_flag&os.ST_RDONLY,'private BF test needs read-only root')
        need((a.receipt is None)==(a.owner_pid is None) and (not a.receipt or a.action!='marker'),'private BF receipt arguments must be paired')
        if a.receipt and a.action=='probe':
            before=immutable_snapshot(root,a.system,a.core)
            verify_marker(root,a.system,a.core,verify_payload=True)
            snap=immutable_snapshot(root,a.system,a.core)
            need(before==snap,'immutable BF payload changed during full verification')
            record=proof_record(root,a.system,a.core,a.rom,a.owner_pid,snap)
        elif a.receipt and a.action=='scope':
            verify_marker(root,a.system,a.core,verify_payload=False)
            snap=immutable_snapshot(root,a.system,a.core)
            consume_proof(a.receipt,proof_record(root,a.system,a.core,a.rom,a.owner_pid,snap))
        else:
            # Direct legacy use still verifies all bytes before any scope.
            verify_marker(root,a.system,a.core,verify_payload=a.action!='marker')
    except (OSError,ValueError,KeyError,TypeError,IndexError) as e:
        print('BananaFront private test integrity refused: '+str(e),file=sys.stderr);return 69
    try:
        if a.action!='marker':
            need(a.rom is not None,'private BF ROM required')
            save,states,bios=test_scope(Path('/data'),a.system,a.core,a.rom,a.action=='scope',root,a.override)
            if a.action=='scope':print(str(save)+'|'+str(states)+'|'+(str(bios) if bios else ''))
    except (OSError,ValueError) as e:
        print('BananaFront private test content/storage refused: '+str(e),file=sys.stderr)
        return 70 if a.action=='probe' else 69
    if a.action=='probe' and a.receipt:
        try:write_proof(a.receipt,record)
        except (OSError,ValueError) as e:
            print('BananaFront private proof creation refused: '+str(e),file=sys.stderr);return 69
    return 0
if __name__=='__main__':sys.exit(main())
