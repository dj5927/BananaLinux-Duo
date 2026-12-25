#!/usr/bin/env python3
"""Private SM7750 A53 SA source/legal/named-build qualification only.

No default build admission. Actual resolved metadata is a proposal; a reviewed
source lock plus a separate actual legal/rights permit are mandatory before
any source/legal or named compilation. Never stage SA runtime, kernel,
firmware, images or OTA. Do not normalize unknown paths or borrow Lite ELF.
"""
import csv,hashlib,json,os,re,runpy,stat,subprocess,sys
from pathlib import Path
HERE=Path(__file__).resolve().parent
g=runpy.run_path(str(HERE.parent/"duolite/public-build-gate.py"))
need=g["need"];canon=g["canon"];digest=g["digest"]
SCHEMA="sm7750-private-sa-source-plan-v3"
SCOPE="private-sm7750-a53-source-only-named-sa-core-witness"
LOCK="tools/sm7750/sa-source-lock.json"
LOCAL_LOCK="sm7750-sa-local-source-lock.json"
STAGE_RECEIPT="v3-all-existing-source-staging-receipt.json"
TRACKED_NULL={"schema":"sm7750-private-sa-tracked-lock-v3","scope":SCOPE,"approved_source_plan_sha256":None,"approved_actual_compile_permit_sha256":None}
ARMS_NAME="armsx2-28dba6071d25398032d830eda9ce3f675ac0e645-selected-source.tar"
ARMS_SHA="7be22824119ebe7509bb3ccbc6bb0545e7b10fba7d192331f488d8d71a195fd3"
PIRRY_NAME="pirry-4b7b7721ad9de6039281390762372f364a1f30a6-selected-source.tar"
PIRRY_SHA="bc20a68101afe4f4aae1fbbcf25d89cd13383c9900edec00837b92e43d89642b"
LIBCHDR_PATH="banana-pirry-native/libchdr-selected-source.tar"
LIBCHDR_SHA="2ce7b81b06cdefa1b7eb1aa3f411fc1e2adfc80c55c70cd2da9cdc7f38675436"
DERIVED={"pirry_positive_source":{"path":PIRRY_NAME,"sha256":PIRRY_SHA,"bytes":20162560,"files":929,"manifest_sha256":"86cf70de300a452c2758ed2eb5fe5ce343bfbc6db49c28fede5832867487b143"},"libchdr_positive_source":{"path":LIBCHDR_PATH,"sha256":LIBCHDR_SHA,"bytes":3522560,"files":275,"manifest_sha256":"2abf545f5984be0ddf3cdd0f5b4dfdb5a50d40dae176b4fd5e1fd089e7db3a1e"}}
SUPER_NAME="superdrastic-38ddea84-source-only.tar.gz"
SUPER_SHA="ce9f01eb5465474e68e201464b2ef169dd7c6e4c4592576bdd41d47027d6cfd9"
ENGINES=("banana-ppsspp-sa202","banana-armsx2","bananads","duo-easyrpg-player","banana-kyuhachi","banana-gbads","banana-duckstation-legacy","banana-pirry-native","banana-flycast2021-offline","duo-superdrastic-witness","libretro-fbneo")
PROVIDERS=("banana-sdl3","banana-sdl3-ttf","banana-armsx2-shaderc","duo-easyrpg-liblcf","banana-gbads-mgba")
FLAGS=("BR2_aarch64","BR2_cortex_a53","BR2_BANANA_SM7750_QUALIFICATION","BR2_BANANA_SM7750_USERSPACE","BR2_BANANA_SM7750_BETA3_CANDIDATE","BR2_BANANA_SM7750_SA_SOURCE_WITNESS","BR2_BANANA_SM7750_RA_VULKAN_COMPILE","BR2_DOWNLOAD_FORCE_CHECK_HASHES","BR2_INIT_NONE","BR2_PACKAGE_BANANA_PPSSPP_SA202_VULKAN","BR2_PACKAGE_BANANA_ARMSX2_SDL3_VULKAN","BR2_PACKAGE_MESA3D_ADRENO","BR2_PACKAGE_VULKAN_LOADER")+tuple("BR2_PACKAGE_"+k.upper().replace("-","_") for k in ENGINES+PROVIDERS)
DENY=("BR2_BANANA_DUOLITE","BR2_BANANA_BOARD_DUO","BR2_BANANA_BOARD_DUOLITE_PLUS","BR2_BANANA_DUOLITE_OWNER_CLEAN_ROOT","BR2_BANANA_DUOLITE_GPU_SA_DEV_INSTALL","BR2_BANANA_DUOLITE_BANANADS_NATIVE_PILOT","BR2_BANANA_DUOLITE_BANANADS_PACKAGE_ONLY","BR2_PACKAGE_BANANA_GBADS_PRIVATE_CANDIDATE_INSTALL","BR2_PACKAGE_BANANA_DUCKSTATION_LEGACY_PRIVATE_CANDIDATE_INSTALL","BR2_PACKAGE_DRASTIC","BR2_PACKAGE_SUPERDRASTIC","BR2_PACKAGE_BANANA_NATIVE3DS","BR2_PACKAGE_LIBRETRO_PPSSPP202","BR2_PACKAGE_FFMPEG_GPL","BR2_PACKAGE_FFMPEG_NONFREE","BR2_PACKAGE_LINUX_FIRMWARE","BR2_PACKAGE_QCOM_ADRENO_FIRMWARE","BR2_PACKAGE_ROCKNIX_EXTRA_FIRMWARE","BR2_PACKAGE_RETROID_SM7750_ADRENO_GMU","BR2_PACKAGE_RETROID_SM7750_UCM","BR2_PACKAGE_WIRELESS_REGDB","BR2_PACKAGE_EUDEV_MODULE_LOADING","BR2_PACKAGE_SDL2_KMSDRM","BR2_PACKAGE_QCOM_RMTFS","BR2_PACKAGE_QCOM_TQFTPSERV","BR2_PACKAGE_HOST_GENIMAGE","BR2_PACKAGE_HOST_DOSFSTOOLS","BR2_PACKAGE_HOST_MTOOLS","BR2_LINUX_KERNEL","BR2_TARGET_ROOTFS_TAR","BR2_TARGET_ROOTFS_SQUASHFS","BR2_TARGET_ROOTFS_EXT2","BR2_TARGET_ROOTFS_CPIO","BR2_PACKAGE_QT6")
def sha_file(p):
    p=Path(p).absolute();need(p.resolve(strict=True)==p and p.is_file() and not p.is_symlink(),"not canonical ordinary source/receipt")
    return g["file_digest"](p)
def obj(p):
    p=Path(p).absolute();sha_file(p);return json.loads(p.read_text())
def private_obj(p):
    p=Path(p).absolute()
    need(p.resolve(strict=True)==p and not p.is_symlink(),"private receipt path is not canonical")
    st=p.stat()
    need(stat.S_ISREG(st.st_mode) and stat.S_IMODE(st.st_mode)==0o400 and st.st_uid==os.getuid() and st.st_nlink==1,"private receipt must be one owner-only read-only ordinary file")
    return obj(p)
def git(repo,*args):
    return subprocess.check_output(["git","-C",str(repo),*args],env={"PATH":"/usr/bin:/bin","LC_ALL":"C","HOME":"/home/banana","GIT_CONFIG_GLOBAL":"/dev/null","GIT_CONFIG_NOSYSTEM":"1","GIT_OPTIONAL_LOCKS":"0"})
def inventory(src):
    src=Path(src).resolve(strict=True)
    need(not git(src,"status","--porcelain").strip(),"source checkout is not clean")
    rows=[]
    for v in git(src,"ls-tree","-rz","--full-tree","HEAD").split(b"\0"):
        if not v:continue
        left,name=v.split(b"\t",1);mode,kind,oid=left.decode().split();name=name.decode()
        need(kind=="blob" and g["path_ok"](name),"unexpected Git source entry")
        rows.append([name,mode,oid])
    return {"entries":len(rows),"sha256":digest(canon(rows))}
def cfg_identity(cfg):
    cfg=Path(cfg).resolve(strict=True);lines=set(cfg.read_text().splitlines())
    need(all(k+"=y" in lines for k in FLAGS) and not any(k+"=y" in lines for k in DENY),"SM A53 source witness config selector missing or forbidden")
    need('BR2_GCC_TARGET_CPU="cortex-a53"' in lines and not any(x.startswith('BR2_GCC_TARGET_CPU=') and x!='BR2_GCC_TARGET_CPU="cortex-a53"' for x in lines),"wrong target CPU")
    for k in ("BR2_ROOTFS_OVERLAY","BR2_ROOTFS_PRE_BUILD_SCRIPT","BR2_ROOTFS_POST_BUILD_SCRIPT","BR2_ROOTFS_POST_FAKEROOT_SCRIPT","BR2_ROOTFS_POST_IMAGE_SCRIPT"):
        values=[v for v in lines if v.startswith(k+"=")]
        need(not values or values==[k+'=""'],"unexpected staged root hook "+k)
    return sha_file(cfg)
def graph(src,br,cfg,info,cache,dl):
    src,br,cfg,info,cache,dl=(Path(p).resolve(strict=True) for p in (src,br,cfg,info,cache,dl))
    need(git(br,"rev-parse","HEAD").decode().strip()==g["BUILDROOT"] and not git(br,"status","--porcelain").strip(),"not exact pinned clean Buildroot")
    config=cfg_identity(cfg)
    need(obj(src/LOCK)==TRACKED_NULL and not (cfg.parent/LOCAL_LOCK).exists() and not (cfg.parent/LOCAL_LOCK).is_symlink(),"metadata observation requires tracked hard-null and no local approval")
    pirry_cache=cache.parent/"pirry-selected-source-cache"
    need(pirry_cache.resolve(strict=True)==pirry_cache and not any(pirry_cache.iterdir()) and not any(cache.iterdir()) and not any(dl.iterdir()),"metadata observation cannot fetch or use populated source archives")
    package=src/"buildroot/package/banana-pirry-native"
    need(sha_file(package/"pirry-source-lock.json")==DERIVED["pirry_positive_source"]["manifest_sha256"] and sha_file(package/"libchdr-selected-source-manifest.json")==DERIVED["libchdr_positive_source"]["manifest_sha256"],"derived source positive manifest changed")
    entries=obj(info);rows={};archives={}
    need(set(ENGINES+PROVIDERS)<=set(entries),"missing exact desired named package graph")
    # Source-only means every selected engine installs NOTHING into target,
    # final images or staging. Shared/static provider staging only when required.
    for k in ENGINES:
        v=entries[k];need(v.get("install_target") is False and v.get("install_staging") is False and v.get("install_images") is False,"unexpected SA target/staging/images install "+k)
    for k in PROVIDERS:
        v=entries[k];need(v.get("install_target") is False and v.get("install_images") is False,"unexpected SA provider target/image install "+k)
    for k in ("banana-sdl3","banana-sdl3-ttf","banana-armsx2-shaderc","duo-easyrpg-liblcf"):
        need(entries[k].get("install_staging") is True,"missing exact build provider "+k)
    need("host-cmake" in entries and "vulkan-loader" in entries and "mesa3d-adreno" in entries and "libdrm" in entries,"missing actual A53 build toolchain/GPU providers")
    for k in ("drastic","superdrastic","banana-native3ds","linux","linux-firmware","qcom-adreno-firmware","rocknix-extra-firmware","host-genimage","qt6base"):
        need(k not in entries,"forbidden source/image graph member "+k)
    for k,v in sorted(entries.items()):
        need(g["TOKEN"].fullmatch(k),"bad package")
        downloads=[]
        for e in v.get("downloads",[]):
            name=e["source"];urls=e["uris"];sub=v.get("dl_dir")
            need(g["TOKEN"].fullmatch(name) and g["TOKEN"].fullmatch(sub) and name not in (".","..") and sub not in (".","..") and urls,"unsafe archive metadata")
            if len(urls)==1 and urls[0].startswith("local+"):
                local={"banana-ui":"ui","bananad":"system/bananad"}.get(k)
                need(local and Path(urls[0][6:]).resolve()==(src/local).resolve(),"unknown local source")
                downloads.append({"source":name,"uris":["local:"+local],"sha256":None});continue
            if k=="banana-armsx2":
                need(name==ARMS_NAME and sub==k and urls==["file+file://"+cache.as_posix()],"unexpected filtered ARMS source cache origin")
                h=g["hash_declarations"](v,name,br,src);need(h==ARMS_SHA,"filtered ARMS archive pin changed")
                row={"source":name,"uris":["derived:armsx2-reviewed-filtered-source"],"sha256":h}
            elif k=="banana-pirry-native" and name==PIRRY_NAME:
                need(sub==k and urls==["file+file://"+pirry_cache.as_posix()],"unexpected Pirry positive-source origin")
                h=g["hash_declarations"](v,name,br,src);need(h==PIRRY_SHA,"Pirry positive-source archive pin changed")
                row={"source":name,"uris":["derived:pirry-reviewed-positive-text-source"],"sha256":h}
            elif k=="duo-superdrastic-witness":
                rel="system/superdrastic-source"
                allowed={"file+"+(src/rel).as_posix(),"file+"+(src/"buildroot").as_posix()+"/../"+rel}
                need(name==SUPER_NAME and sub==k and len(urls)==1 and urls[0] in allowed,"unexpected source-only SuperDrastic companion archive origin")
                h=g["hash_declarations"](v,name,br,src);need(h==SUPER_SHA==sha_file(src/rel/name),"source-only SuperDrastic archive changed")
                row={"source":name,"uris":["repo-file:"+rel],"sha256":h}
            elif any(u.startswith(("file+","file://")) for u in urls):
                row=g["repo_file_download"](k,name,sub,urls,v,br,src)
            else:
                for u in urls:
                    if k=="bananads" and u=="wget+https://github.com/Bananalinux/SuperDrastic/archive":g["origin"](u[5:])
                    else:g["origin"](u)
                row={"source":name,"uris":urls,"sha256":g["hash_declarations"](v,name,br,src)}
            key=sub+"/"+name;need(key not in archives or archives[key]==row["sha256"],"conflicting exact archive identity")
            archives[key]=row["sha256"];downloads.append(row)
        rows[k]={"version":v.get("version"),"licenses":v.get("licenses"),"license_files":v.get("license_files",[]),"redistributable":v.get("redistributable"),"dl_dir":v.get("dl_dir"),"dependencies":sorted(v.get("dependencies",[])),"downloads":downloads,"install_target":v.get("install_target"),"install_staging":v.get("install_staging"),"install_images":v.get("install_images")}
    need(archives.get("banana-pirry-native/"+PIRRY_NAME)==PIRRY_SHA and not any(n.startswith("banana-pirry-native/banana-pirry-native-") for n in archives),"whole Pirry upstream archive forbidden in SM witness")
    return {"schema":SCHEMA,"scope":SCOPE,"reviewed":False,"source_commit":git(src,"rev-parse","HEAD").decode().strip(),"derived_sources":DERIVED,"derived_sources_sha256":digest(canon(DERIVED)),"source_inventory":inventory(src),"buildroot_commit":g["BUILDROOT"],"config_sha256":config,"canonical_graph":rows,"graph_sha256":digest(canon(rows)),"archive_sha256s":archives,"archive_map_sha256":digest(canon(archives)),"package_count":len(rows),"archive_count":len(archives),"runtime_admitted":False,"bootable":False,"ota_ready":False,"redistribution_admitted":False}
def exact_plan(p,cfg,src,br):
    p=Path(p).resolve(strict=True);src=Path(src).resolve(strict=True);br=Path(br).resolve(strict=True)
    cfg=Path(cfg).absolute()
    need(p.name=="sm7750-sa-source-plan.json" and cfg.parent==p.parent and cfg.name==".config" and cfg.resolve(strict=True)==cfg,"foreign plan/config location")
    plan=obj(p)
    need(obj(src/LOCK)==TRACKED_NULL,"tracked source approval must remain hard-null")
    need(plan.get("schema")==SCHEMA and plan.get("scope")==SCOPE and plan.get("reviewed") is False and plan.get("runtime_admitted") is False and plan.get("bootable") is False and plan.get("ota_ready") is False and plan.get("redistribution_admitted") is False,"wrong source-only observation scope")
    local=p.parent/LOCAL_LOCK
    need(local.is_file(),"NO independently reviewed exact SM SA source graph")
    lock=private_obj(local)
    need(lock.get("schema")=="sm7750-private-sa-local-source-lock-v3" and lock.get("scope")==SCOPE and lock.get("approved_source_plan_sha256") is not None,"NO independently reviewed exact SM SA source graph")
    need(lock["approved_source_plan_sha256"]==sha_file(p) and plan["config_sha256"]==cfg_identity(cfg)==lock["config_sha256"] and plan["source_inventory"]==inventory(src)==lock["source_inventory"] and plan["source_commit"]==git(src,"rev-parse","HEAD").decode().strip()==lock["source_commit"] and plan["buildroot_commit"]==git(br,"rev-parse","HEAD").decode().strip()==g["BUILDROOT"],"exact SM SA config/source/plan changed")
    receipt_path=p.parent.parent/STAGE_RECEIPT
    receipt=private_obj(receipt_path)
    need(sha_file(receipt_path)==lock.get("approved_source_staging_receipt_sha256") and receipt.get("schema")=="sm7750-private-sa-v3-all-existing-source-staging-v1" and receipt.get("source_plan_sha256")==sha_file(p) and receipt.get("archive_count")==plan["archive_count"] and receipt.get("compile_admitted") is False and receipt.get("runtime_admitted") is False and receipt.get("public_admitted") is False and receipt.get("bootable") is False and receipt.get("ota_ready") is False,"wrong exact scoped source staging receipt")
    need(set(receipt["archive_rows"])==set(plan["archive_sha256s"]) and all(receipt["archive_rows"][n]["sha256"]==h for n,h in plan["archive_sha256s"].items()),"staging receipt archive roster changed")
    for n,h in plan["archive_sha256s"].items():
        need(g["path_ok"](n) and sha_file(p.parent.parent/"dl"/n)==h,"approved actual source archive absent/different "+n)
    need(plan["graph_sha256"]==digest(canon(plan["canonical_graph"]))==lock["graph_sha256"] and plan["archive_map_sha256"]==digest(canon(plan["archive_sha256s"]))==lock["archive_map_sha256"],"SM SA exact graph/archive digest changed")
    cache=p.parent.parent/"armsx2-source-cache"
    need(cache.resolve(strict=True)==cache and {x.name for x in cache.iterdir()}=={ARMS_NAME} and sha_file(cache/ARMS_NAME)==ARMS_SHA and (cache/ARMS_NAME).stat().st_size==70041600,"exact filtered ARMS source input absent/different")
    pirry_cache=p.parent.parent/"pirry-selected-source-cache"
    need(plan.get("derived_sources")==DERIVED and plan.get("derived_sources_sha256")==digest(canon(DERIVED))==lock.get("derived_sources_sha256"),"derived positive-source contract changed")
    need(pirry_cache.resolve(strict=True)==pirry_cache and {x.name for x in pirry_cache.iterdir()}=={PIRRY_NAME} and sha_file(pirry_cache/PIRRY_NAME)==PIRRY_SHA and (pirry_cache/PIRRY_NAME).stat().st_size==DERIVED["pirry_positive_source"]["bytes"],"exact Pirry positive text source absent/different")
    libchdr=p.parent.parent/"dl"/LIBCHDR_PATH
    need(sha_file(libchdr)==LIBCHDR_SHA and libchdr.stat().st_size==DERIVED["libchdr_positive_source"]["bytes"],"exact separate libchdr positive text source absent/different")
    return plan,lock
def gate(phase,cfg,p,src,br):
    need(phase in ("source","compile"),"invalid named gate phase")
    plan,lock=exact_plan(p,cfg,src,br)
    if phase=="compile":
        permit=Path(p).parent/"sm7750-sa-compile-permit.json"
        need(lock.get("approved_actual_compile_permit_sha256") is not None,"NO independently reviewed exact actual legal/compile permit")
        q=private_obj(permit)
        need(sha_file(permit)==lock["approved_actual_compile_permit_sha256"] and q.get("schema")=="sm7750-private-sa-compile-permit-v1" and q.get("scope")=="private-sm7750-a53-named-compile-only" and q.get("source_plan_sha256")==lock["approved_source_plan_sha256"] and q.get("actual_legal_exit_code")==0 and q.get("actual_notice_reviewed") is True and q.get("bootable") is False and q.get("ota_ready") is False and q.get("runtime_admitted") is False and q.get("redistribution_admitted") is False,"wrong actual scoped compile permit")
        # Actual archive and legal report bytes must still match review before
        # any named package build, not just a previous Lite receipt.
        work=Path(p).parent.parent
        for name,h in plan["archive_sha256s"].items():need(g["path_ok"](name) and sha_file(work/"dl"/name)==h,"actual approved source changed "+name)
        need(private_obj(Path(p).parent/"sm7750-sa-legal-result.json").get("actual_legal_exit_code")==0 and sha_file(Path(p).parent/"sm7750-sa-legal-result.json")==q["actual_legal_result_sha256"],"actual reviewed legal result changed")
    return True
def legal_report(p,cfg,src,br,rc):
    plan,lock=exact_plan(p,cfg,src,br);p=Path(p).resolve(strict=True);work=p.parent.parent
    for name,h in plan["archive_sha256s"].items():need(g["path_ok"](name) and sha_file(work/"dl"/name)==h,"actual source archive differs "+name)
    log=work/"sa-legal-info.log";legal=p.parent/"legal-info"
    need(int(rc)==0 and (legal/"README").is_file(),"actual legal-info incomplete")
    traces={"log":log.read_text(errors="replace"),"readme":(legal/"README").read_text(errors="replace")}
    errors={k:[v for v in text.splitlines() if v.strip().startswith("ERROR:")] for k,text in traces.items()}
    warnings={k:[v for v in text.splitlines() if v.strip().startswith("WARNING:")] for k,text in traces.items()}
    need(not any(errors.values()),"actual SA legal-info errors")
    notices={};manifests={}
    for folder in ("licenses","host-licenses"):
        d=legal/folder;need(d.is_dir() and d.resolve(strict=True)==d,"actual notice tree missing")
        for path in d.rglob("*"):
            need(not path.is_symlink(),"unexpected notice symlink")
            if path.is_file():notices[path.relative_to(legal).as_posix()]=sha_file(path)
    for name in ("manifest.csv","host-manifest.csv"):
        f=legal/name;rows=list(csv.reader(f.open(newline="",encoding="utf-8")))
        need(len(rows)>1 and rows[0][0].strip().upper()=="PACKAGE","actual manifest missing")
        manifests[name]={"sha256":sha_file(f),"rows":len(rows)-1}
    # Source declaration hashes for every exact new engine/provider license,
    # compared to actual extracted legal-info bytes. Registry source remains
    # private; FBNeo NC and Saturn EULA are not public redistribution grants.
    raw=obj(work/"show-info.json")
    for name in ENGINES+PROVIDERS:
        v=plan["canonical_graph"][name]
        for n in v["license_files"]:
            expected=g["hash_declarations"](raw[name],n,Path(br),Path(src))
            rel="licenses/"+name+"-"+v["version"]+"/"+n
            need(notices.get(rel)==expected,"actual SA license notice mismatch: "+rel)
    result={"schema":"sm7750-private-sa-legal-result-v1","scope":SCOPE,"source_plan_sha256":sha_file(p),"actual_legal_exit_code":int(rc),"warnings":warnings,"errors":errors,"manifests":manifests,"notice_count":len(notices),"notice_sha256s":notices,"bootable":False,"runtime_admitted":False,"redistribution_admitted":False,"ota_ready":False}
    out=p.parent/"sm7750-sa-legal-result.json"
    with out.open("xb") as f:f.write(canon(result))
    out.chmod(0o400)
    print("Actual SM SA legal observation; independent review still required",sha_file(out))
if __name__=="__main__":
    try:
        a=sys.argv[1:]
        if len(a)==7 and a[0]=="observe":
            plan=graph(*a[1:])
            print(canon(plan).decode(),end="")
        elif len(a)==6 and a[0]=="gate":
            gate(*a[1:]);print("PASS")
        elif len(a)==6 and a[0]=="legal-report":
            legal_report(*a[1:])
        else:raise ValueError("unknown SM SA source-only gate action")
    except (OSError,ValueError,KeyError,TypeError,subprocess.SubprocessError) as e:print("REFUSED:",e,file=sys.stderr);sys.exit(1)
