#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-or-later
"""SM7750 native EasyCast source/link witness preparation only; no build or runtime."""
import hashlib,json,os,stat,subprocess,sys,tarfile
from pathlib import Path,PurePosixPath
HERE=Path(__file__).resolve().parent
OWNER=HERE.parent/"banana-easycast-owner-test"
ARCHIVE_SHA="290194a5c07080b0c96b101b475ab784a2c816af8a51381142ad9b54fb2e24ee"
PREP_COMMIT="c825458f69a1b3080c7ed9837884bb3c3880ee61"
UPSTREAM="b6ae933549ea1b6d91a37a828fe60f971552a838"
PRE_TREE="e3f40d8ddaa095a6cc7ec58006c414956e313052a3f5f56a3e1c6ea52c877b4e"
POST_TREE="15429e804178bcac418c0f0f87efd761d80f588420db493200cc6d48eb62a29c"
PRE_MAIN="ba1cf4f771afbf9290092e373b038b2703d86a9cbfbd717b08ba9fdc2d01c0bd"
POST_MAIN="edd533de8a7ef8d3974761b9bbb6e60d146c0e8f2c71ce43b2589f471e2783e1"
SDL_SHA="5f5993c530f084535c65a6879e9b26ad441169b3e25d789d83287040a9ca5165"
SDL_NOTICE="97f35b302b361680ec1e891e95d2d52097bb95abff361434916d99dc1305f127"
PINNED={
"prepare-source.py":"bd3c89c319911413099121a90a4899e264de3a5bf63d6463e0382aecbf0e4037",
"prepare-first.py":"812229a651803c41c8e0a706d6af03511a58fc4586ceb9104fad5c73dff6be61",
"prepare-second.py":"4c9c5050b85021a61c4352ef0b65ae6d8d0e24dc04afd1de6c4f56076021de66",
"private-transforms-first.json":"d0132efc2b65addaa9a1832d5aa004e8b9b963330f0a94b38e252682e2f2e0d9",
"private-transforms-second.json":"cb5237f73240bec820d0166a6852f5d18083ac2c43fa44d00d9554b521f4b3c2",
"private-transforms-third.patch":"fb9b5ca69c5b30c902ce77c8b29fb43d9fc2e076f4d6a526e20ef650ac12d28f",
"private-transforms-fourth.patch":"b2597e1361cc5ebfef1d24b51166d7ee64c23c9b9aacf94e11396fb0811edcbb",
"supplemental-cmake-text.json":"1a74b381addeb730a9458a072bbb71d8633dc09ecb8e4515870f173671ed11e7",
"selected-source-inventory.json":"914466095156e8b7cd2c228e65a620a7b54614d60809e77930fa57caaa9c1f69",
"collect-notices.py":"2755b1808bcccde4e99bff0b5b5c8ebffc922ba93631ef6b35a998e19414f635"}
MODELS={
"retroid-duo":{"fdt_model":"Retroid Pocket Duo","compatible":("retroidpocket,duo","qcom,eliza"),"top_touch":("i2c8","focaltech,ft5452"),"refresh":(60,120)},
"retroid-duo-lite-plus":{"fdt_model":"Retroid Pocket Duo Lite Plus","compatible":("retroidpocket,duo-lite-plus","retroidpocket,duo","qcom,eliza"),"top_touch":("i2c8","himax,hx83112a"),"refresh":(60,)}}
TOP=("DSI-1",1080,1920,270,1920,1080)
BOTTOM=("DSI-2",1280,960,0,1280,960)
def need(ok,msg):
    if not ok:raise ValueError(msg)
def model_plan(profile,selection,fdt_model,compatible,top,bottom,top_touch,bottom_touch,refresh,full_master=False):
    """Requirements only, never open devices, launch or confer physical qualification."""
    need(profile in MODELS and selection==profile,"unknown or wrong explicit model selection")
    d=MODELS[profile]
    need(fdt_model==d["fdt_model"] and tuple(compatible)==d["compatible"],"wrong model FDT")
    need(tuple(top)==TOP and tuple(bottom)==BOTTOM and tuple(top_touch)==d["top_touch"] and tuple(bottom_touch)==("i2c6","focaltech,ft5452"),"foreign display or touch route")
    need(refresh in d["refresh"] and full_master is False,"unqualified refresh or DRM master")
    return {"profile":profile,"route_requirement":"native-standalone-sdl2-top-only, exact SM shared owner verifier, inherited DSI-1 lease; independent lower DSI-2 owner","physical_qualified":False,"runtime_admitted":False,"compile_admitted":False,"public_distribution":False}
def sha(p):
    p=Path(p).absolute();need(p.resolve(strict=True)==p and p.is_file() and not p.is_symlink(),"noncanonical source input")
    with p.open("rb") as f:return hashlib.file_digest(f,"sha256").hexdigest()
def tree_sha(root):
    h=hashlib.sha256();count=0;size=0
    deny={".wav",".mp3",".flac",".ogg",".mp4",".avi",".bin",".rom",".chd",".png",".jpg",".jpeg",".ttf",".otf",".so",".dll",".lib",".a"}
    for p in sorted(root.rglob("*")):
        need(not p.is_symlink(),"source symlink")
        if p.is_file():
            data=p.read_bytes()
            need(b"\0" not in data and p.suffix.lower() not in deny,"non-source text member "+str(p.relative_to(root)))
            h.update(p.relative_to(root).as_posix().encode()+b"\0"+hashlib.sha256(data).hexdigest().encode()+b"\0");count+=1;size+=len(data)
        else:need(p.is_dir(),"unexpected special source node")
    return count,h.hexdigest(),size
def guard_only(raw):
    need(hashlib.sha256(raw).hexdigest()==PRE_MAIN,"wrong exact prepared main")
    a=raw.index(b"static bool banana_marker(");b=raw.index(b"int main(int argc, char* argv[])",a)
    patch=b"""// SM7750 Cortex-A53 source/link witness only. The actual model runtime,
 // inherited lease, input/audio and save contract is not admitted.
static bool banana_sm7750_source_witness(int argc,char **argv)
{
	(void)argc;
	(void)argv;
	volatile bool compile_only = true;
	return !compile_only;
}
"""
    old=b'	if (!banana_private_top(argc,argv)) { fprintf(stderr,"Owner-local EasyCast top-only test refused\\n"); return 69; }'
    new=b'	if (!banana_sm7750_source_witness(argc,argv)) { fprintf(stderr,"SM7750 EasyCast source witness refuses runtime\\n"); return 69; }'
    need(raw.count(old)==1,"runtime entry shape changed")
    result=(raw[:a]+patch+raw[b:]).replace(old,new,1)
    need(all(x not in result for x in (b"banana_private_top",b"banana_marker(",b"banana_env(",b"duolite-flycast-sa-owner-test",b"duolite-owner-local-sd-test",b"BANANA_FLYCAST_OWNER_TEST",b"/run/sd2/roms")),"foreign runtime admission path remained")
    need(hashlib.sha256(result).hexdigest()==POST_MAIN,"guard transform changed")
    return result
def private_write(p,b):
    with os.fdopen(os.open(p,os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW,0o600),"wb") as f:f.write(b);f.flush();os.fsync(f.fileno())
    p.chmod(0o400)
def prepare(archive,scratch,sdl_archive):
    need(os.getuid()==os.geteuid()!=0,"source-only preparation requires non-root")
    need(len(Path("/proc/net/route").read_text().splitlines())<=1,"source witness must be offline")
    os.umask(0o077)
    archive=Path(archive).absolute();sdl_archive=Path(sdl_archive).absolute();scratch=Path(scratch).absolute()
    need(sha(archive)==ARCHIVE_SHA and archive.stat().st_size==186427924,"owner GPL source archive changed")
    need(sha(sdl_archive)==SDL_SHA,"wrong exact A53 SDL2 source archive")
    need(scratch.parent.resolve(strict=True)==scratch.parent and not scratch.exists() and not scratch.is_symlink(),"scratch must be new ordinary parent")
    for n,h in PINNED.items():need(sha(OWNER/n)==h,"public preparation changed "+n)
    header=HERE.parents[1]/"board/duolite/rocknix-dc-saturn/banana-blank-vmu.h"
    need(sha(header)=="9fca1f94e231921cc3833f432f24ef175bd54ad2da6609c73b0dcca076a9b6a3","blank VMU source changed")
    subprocess.run([sys.executable,"-B",str(OWNER/"prepare-source.py"),str(archive),str(scratch),str(header)],check=True)
    src=scratch/"selected-source";n,h,_=tree_sha(src);need(n==5218 and h==PRE_TREE,"prepared exact source tree changed")
    main=src/"core/linux-dist/main.cpp";main.write_bytes(guard_only(main.read_bytes()))
    n,h,size=tree_sha(src);need(n==5218 and h==POST_TREE and size==72525208,"SM guard-only source tree changed")
    # Collect the actual source notices with the stock A53 SDL2 license bytes,
    # not the Lite private SDL2 ELF or a fabricated separate notice.
    lic=scratch/"a53-sdl2-notice";lic.mkdir(mode=0o700)
    with tarfile.open(sdl_archive,"r:gz") as ta:
        hits=[m for m in ta if m.name=="SDL2-2.32.10/LICENSE.txt"]
        need(len(hits)==1 and hits[0].isfile(),"exact SDL2 notice missing")
        data=ta.extractfile(hits[0]).read()
    need(hashlib.sha256(data).hexdigest()==SDL_NOTICE,"actual SDL2 notice changed")
    private_write(lic/"LICENSE.txt",data)
    no=scratch/"easycast-a53-source-notices.txt";nm=scratch/"easycast-a53-source-notice-manifest.json"
    subprocess.run([sys.executable,"-B",str(OWNER/"collect-notices.py"),str(src),str(lic),str(no),str(nm)],check=True)
    no.chmod(0o400);nm.chmod(0o400)
    m=json.loads(nm.read_text())
    need(m.get("public_distribution") is False and m.get("unresolved_independent")==["chdpsr","md5","miniupnpc LICENSE alias"],"unresolved source notice scope changed")
    receipt={"schema":"sm7750-easycast-native-source-only-witness-v1","upstream_commit":UPSTREAM,"original_preparation_commit":PREP_COMMIT,"archive_sha256":ARCHIVE_SHA,"prepared_source_before_guard_sha256":PRE_TREE,"guard_only_main_before_sha256":PRE_MAIN,"guard_only_main_after_sha256":POST_MAIN,"prepared_a53_source_tree_sha256":h,"text_source_files":n,"text_source_bytes":size,"source_notice_manifest_sha256":sha(nm),"source_notices_sha256":sha(no),"unresolved_independent_notices":m["unresolved_independent"],"sdl2_source_archive_sha256":SDL_SHA,"sdl2_notice_sha256":SDL_NOTICE,"target_cpu":"cortex-a53","source_date_epoch":1798175902,"native_target":"flycast","libretro":False,"compile_admitted":False,"runtime_admitted":False,"physical_qualified":False,"public_distribution":False,"ota_ready":False}
    out=scratch/"sm7750-easycast-source-witness-receipt.json"
    private_write(out,json.dumps(receipt,sort_keys=True,separators=(",",":")).encode()+b"\n")
    print("PASS exact SM A53 native EasyCast source-only guard; receipt",sha(out))
if __name__=="__main__":
    try:
        need(len(sys.argv)==4,"expected local GPL source archive, new scratch, exact local A53 SDL2 source archive")
        prepare(*sys.argv[1:])
    except (OSError,ValueError,KeyError,subprocess.SubprocessError) as exc:sys.exit("REFUSED: "+str(exc))
