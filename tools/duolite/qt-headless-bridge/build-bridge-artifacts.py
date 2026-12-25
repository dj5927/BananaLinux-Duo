# SPDX-License-Identifier: MIT
"""Separate private AArch64 bridge/diagnostic link after actual named builds.
Run only with independent review of exact source file identities and actual
model-specific build results. No rootfs install, device or physical claim.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import runpy
import shlex
import subprocess

FILES=("bridge-wire.h","banana-weston-parent-module.c","banana-weston-capture-peer.c","banana-qt-widget-diagnostic.cpp")
BOOTLIN_SHA="dfb47eee874eef9e8a7fc042eee4e0a183f444b6bcde6a82fef8f009918389c9"
ROOT=Path(__file__).resolve().parent
Q=runpy.run_path(str(ROOT.parent/"qt6121-common-runtime/run-package-compile.py"))
need=Q["need"];sha=Q["sha"];read=Q["read"];resources=Q["resources"]


def ordinary(p):
    need(p.is_dir() and p.resolve(strict=True)==p.absolute(),"noncanonical actual directory "+str(p));return p


def tool(host,name):
    p=host/"bin"/name;f=p.resolve(strict=True)
    need(f.is_relative_to(host) and f.is_file() and os.access(f,os.X_OK),"missing actual target SDK tool "+name)
    return p


def run(cmd,env=None,timeout=120):
    return subprocess.check_output([str(x) for x in cmd],env=env,text=True,stderr=subprocess.STDOUT,timeout=timeout)


def exact_config(build,plan,model,kind):
    cfg=build/".config";lines=cfg.read_text().splitlines();digest=sha(cfg)
    need([l for l in lines if l.startswith("BR2_aarch64=")]==["BR2_aarch64=y"] and
         [l for l in lines if l.startswith("BR2_TOOLCHAIN_EXTERNAL_PREFIX=")]==['BR2_TOOLCHAIN_EXTERNAL_PREFIX="$(ARCH)-linux"'],
         "actual resolved pinned AArch64 SDK prefix mismatch")
    if kind=="weston":
        graph=build/"weston-show-info.json"
        need(plan["config_sha256"]==digest,"actual Weston resolved config drift")
    else:
        graph=build/"qt-runtime-show-info-clean-origins.json"
        observed=read(build/"qt-runtime-graph-observation-clean-origins.json")["config"]
        need(observed["model"]==model and observed["resolved_config_sha256"]==digest,
             "actual Qt resolved config observation drift")
    need(sha(graph)==plan["graph_file_sha256"],"actual named SDK show-info drift")
    return digest


def exact_toolchain(build,host):
    # Actual named package builds use the externally pinned Bootlin prefix,
    # not Buildroot's target tuple as the executable prefix. No PATH or
    # alternate-prefix search and no manufactured staging symlink.
    wrapper=host/"bin/toolchain-wrapper"
    need(wrapper.resolve(strict=True)==wrapper and wrapper.is_file() and os.access(wrapper,os.X_OK),
         "actual pinned SDK wrapper missing")
    root=ordinary(host/"aarch64-buildroot-linux-gnu/sysroot")
    compilers=[];evidence={"wrapper_sha256":sha(wrapper),"real_compilers":{}}
    for suffix in ("gcc","g++"):
        n="aarch64-linux-"+suffix
        p=tool(host,n)
        real_alias=host/"bin"/(n+".br_real")
        ext=host/"opt/ext-toolchain/bin"
        ext_alias=ext/(n+".br_real")
        actual=ext/("aarch64-buildroot-linux-gnu-"+suffix+".br_real")
        need(p.is_symlink() and os.readlink(p)=="toolchain-wrapper" and p.resolve(strict=True)==wrapper and
             real_alias.is_symlink() and os.readlink(real_alias)=="../opt/ext-toolchain/bin/"+n+".br_real" and
             ext_alias.is_symlink() and os.readlink(ext_alias)==actual.name and
             real_alias.resolve(strict=True)==actual and actual.resolve(strict=True)==actual and
             actual.is_file() and os.access(actual,os.X_OK),"actual SDK compiler alias chain mismatch "+n)
        need(run([p,"-dumpmachine"]).strip()=="aarch64-buildroot-linux-gnu" and
             Path(run([p,"-print-sysroot"]).strip())==root,"actual compiler target/sysroot drift "+n)
        compilers.append(p);evidence["real_compilers"][n]={"path":actual.relative_to(host).as_posix(),"sha256":sha(actual)}
    if os.path.lexists(build/"staging"):
        need((build/"staging").resolve(strict=True)==root,"unexpected actual staging alias")
    evidence["sysroot"]=root.relative_to(host).as_posix()
    return (*compilers,root,evidence)


def build_evidence(build,model,kind,legalsha):
    build=ordinary(build)
    need(build.name==model and re.fullmatch(r"[0-9a-f]{64}",legalsha),"wrong exact model/legal SHA")
    stem="weston" if kind=="weston" else "runtime"
    need((build/(stem+"-compile.exit")).read_text().strip()=="0" and sha(build/(stem+"-legal-audit.json"))==legalsha,
         "actual named target not completed/reviewed "+kind)
    plan=read(build/(stem+"-source-plan.json"));arc=read(build/(stem+"-archive-receipt.json"))
    legal=read(build/(stem+"-legal-audit.json"))
    need(plan["model"]==model and arc["plan_sha256"]==sha(build/(stem+"-source-plan.json")) and
         legal["plan_sha256"]==arc["plan_sha256"] and legal["archive_receipt_sha256"]==sha(build/(stem+"-archive-receipt.json")) and
         legal["exit_code"]==0 and legal["errors"]==[] and legal["distribution_approved"] is False,
         "actual prior build evidence drift")
    pin="toolchain-external-bootlin/aarch64--glibc--stable-2025.08-1.tar.xz"
    need(arc["archives"][pin]["sha256"]==BOOTLIN_SHA==sha(build/"dl"/pin),"wrong actual model toolchain")
    configsha=exact_config(build,plan,model,kind)
    host=ordinary(build/"host")
    gcc,gxx,sysroot,compiler_evidence=exact_toolchain(build,host)
    target=ordinary(build/"target")
    pc=tool(host,"pkg-config")
    env={"PATH":"/usr/bin:/bin","HOME":str(build/"home"),"LC_ALL":"C.UTF-8","TZ":"UTC","CCACHE_DISABLE":"1",
         "PKG_CONFIG_SYSROOT_DIR":str(sysroot),"PKG_CONFIG_LIBDIR":str(sysroot/"usr/lib/pkgconfig")+":"+str(sysroot/"usr/share/pkgconfig"),
         "PKG_CONFIG_PATH":""}
    return {"build":build,"host":host,"gcc":gcc,"gxx":gxx,"sysroot":sysroot,"target":target,"pc":pc,"env":env,
            "evidence":{"legal_sha256":legalsha,"source_plan_sha256":sha(build/(stem+"-source-plan.json")),
                "archive_receipt_sha256":sha(build/(stem+"-archive-receipt.json")),
                "compile_log_sha256":sha(build/(stem+"-compile.log")),"compiler_version":run([gcc,"--version"]).splitlines()[0],
                "resolved_config_sha256":configsha,"graph_file_sha256":plan["graph_file_sha256"],
                "actual_sdk":compiler_evidence,
                "toolchain_archive_sha256":BOOTLIN_SHA}}


def pkg(sdk,names):
    env=sdk["env"];pc=sdk["pc"];root=sdk["sysroot"]
    versions={n:run([pc,"--modversion",n],env).strip() for n in names}
    args=shlex.split(run([pc,"--cflags","--libs",*names],env).strip())
    for i,arg in enumerate(args):
        if arg.startswith(("-I","-L")) and len(arg)>2:
            p=Path(arg[2:]);need(p.is_absolute() and p.resolve(strict=True).is_relative_to(root),"host package flag "+arg)
        elif arg in ("-I","-L","-isystem"):
            need(i+1<len(args) and Path(args[i+1]).is_absolute() and Path(args[i+1]).resolve(strict=True).is_relative_to(root),"host package path")
        elif arg.startswith("/"):
            need(Path(arg).resolve(strict=True).is_relative_to(root),"unbound package path")
        need("rpath" not in arg.lower() and not arg.startswith(("-fplugin","-specs=","-Wl,--dynamic-linker")),"unsafe runtime linker flag")
    return versions,args


def artifact(path,kind,sdk):
    data=run(["readelf","-W","-h",path])
    need("AArch64" in data,"not actual AArch64 bridge artifact")
    d=run(["readelf","-W","-d",path])
    needed=re.findall(r"\(NEEDED\).*?\[([^\]]+)\]",d)
    need(not re.search(r"\((?:RPATH|RUNPATH)\)",d),"build RPATH in bridge artifact")
    required={"module":("libweston-14.so","libwayland-server.so"),"peer":("libwayland-client.so",),
              "widget":("libQt6Widgets.so.6","libQt6Gui.so.6","libQt6Core.so.6")}[kind]
    need(all((p in needed if kind=="widget" else any(n==p or n.startswith(p+".") for n in needed)) for p in required),
         "actual unexpected linked ABI "+kind)
    if kind=="module":
        syms=run(["readelf","--dyn-syms","--wide",path])
        need(re.search(r"GLOBAL\s+DEFAULT\s+\d+\s+wet_module_init\b",syms),"actual Weston module entrypoint missing")
    else:
        need("Requesting program interpreter: /lib/ld-linux-aarch64.so.1" in run(["readelf","-W","-l",path]),"wrong target loader")
    A=runpy.run_path(str(ROOT.parent/"qt6121-common-runtime/audit-target.py"))
    providers={}
    for n in needed:
        f=A["provider"](sdk["target"],n)
        providers[n]={"path":f.relative_to(sdk["target"]).as_posix(),"bytes":f.stat().st_size,"sha256":sha(f)}
    return {"file":path.name,"bytes":path.stat().st_size,"sha256":sha(path),"needed":needed,"providers":providers}


def main(a):
    output=a.output.absolute();src=ordinary(a.source.absolute())
    need(output.parent.resolve(strict=True)==output.parent and not output.exists() and a.ack_private_link and
         os.getuid()!=0 and os.readlink("/proc/self/ns/net")!=a.parent_netns and
         set(os.sched_getaffinity(0))=={int(n) for n in a.cpus.split(",")} and len(os.sched_getaffinity(0))==2 and
         resources(output.parent),"separate reviewed unprivileged offline link required")
    proof=read(a.source_review);need(proof["scope"]=="reviewed private fixed Qt bridge source link only" and
           proof["model"]==a.model and proof["distribution_approved"] is False and proof["physical_qualified"] is False and
           proof["files"]=={n:sha(src/n) for n in FILES},"exact independently reviewed bridge sources required")
    sdk=build_evidence((a.weston_build if a.part=="weston" else a.qt_build).absolute(),a.model,a.part,
                       a.weston_legal_sha256 if a.part=="weston" else a.qt_legal_sha256)
    output.mkdir(mode=0o700)
    receipt={"scope":"actual private fixed Qt bridge artifact links only","model":a.model,"part":a.part,
             "source_review_sha256":sha(a.source_review),"source_files":proof["files"],"prior_build":sdk["evidence"],
             "physical_qualified":False,"runtime_admitted":False,"distribution_approved":False,"artifacts":{}}
    env=sdk["env"]
    if a.part=="weston":
        weston_src=ordinary(sdk["build"]/"build/weston-14.0.2")
        scanner=tool(sdk["host"],"wayland-scanner")
        need("1.25.0" in run([scanner,"--version"]),"wrong actual Wayland host scanner")
        xml=weston_src/"protocol/weston-output-capture.xml"
        header=output/"weston-output-capture-client-protocol.h";code=output/"weston-output-capture-protocol.c"
        run([scanner,"client-header",xml,header]);run([scanner,"private-code",xml,code])
        versions,flags=pkg(sdk,("libweston-14","wayland-server","pixman-1","xkbcommon"))
        need(versions["libweston-14"]=="14.0.2" and versions["wayland-server"]=="1.25.0","wrong actual Weston ABI")
        module=output/"banana-parent-capture.so"
        run([sdk["gcc"],"-std=gnu11","-Wall","-Wextra","-Werror","-O2","-fPIC","-fvisibility=hidden","-shared",
             "-Wl,--no-undefined,-z,relro,-z,now","-I"+str(src),"-I"+str(weston_src),"-I"+str(weston_src/"include"),
             src/"banana-weston-parent-module.c","-o",module,*flags],env)
        receipt["artifacts"]["module"]=artifact(module,"module",sdk)
        versions_peer,peerflags=pkg(sdk,("wayland-client",));need(versions_peer["wayland-client"]=="1.25.0","wrong actual peer Wayland")
        peer=output/"qt-weston-capture-peer"
        run([sdk["gcc"],"-std=gnu11","-Wall","-Wextra","-Werror","-O2","-Wl,-z,relro,-z,now","-I"+str(src),"-I"+str(output),
             src/"banana-weston-capture-peer.c",code,"-o",peer,*peerflags],env)
        receipt["artifacts"]["peer"]=artifact(peer,"peer",sdk)
        receipt["weston_protocol"]={"xml_sha256":sha(xml),"header_sha256":sha(header),"code_sha256":sha(code)}
        receipt["pkg_versions"]={**versions,**versions_peer}
    else:
        versions,flags=pkg(sdk,("Qt6Widgets","Qt6Gui","Qt6Core"))
        need(set(versions.values())=={"6.12.1"},"wrong actual exact Qt Widgets SDK")
        widget=output/"qt-widget-diagnostic"
        run([sdk["gxx"],"-std=c++17","-Wall","-Wextra","-Werror","-O2","-fPIC","-Wl,-z,relro,-z,now",
             src/"banana-qt-widget-diagnostic.cpp","-o",widget,*flags],env)
        receipt["artifacts"]["widget"]=artifact(widget,"widget",sdk);receipt["pkg_versions"]=versions
    with (output/"artifact-receipt.json").open("x") as f:json.dump(receipt,f,sort_keys=True,separators=(",",":"));f.write("\n")
    print(json.dumps(receipt,sort_keys=True))


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--model",choices=("lite","sm7750"),required=True);parser.add_argument("--part",choices=("weston","widget"),required=True)
    for k in ("source","source-review","output"):parser.add_argument("--"+k,type=Path,required=True)
    for k in ("weston-build","qt-build"):parser.add_argument("--"+k,type=Path)
    for k in ("weston-legal-sha256","qt-legal-sha256"):parser.add_argument("--"+k)
    parser.add_argument("--parent-netns",required=True);parser.add_argument("--cpus",required=True);parser.add_argument("--ack-private-link",action="store_true")
    args=parser.parse_args()
    try:
        need((args.part=="weston" and args.weston_build and args.weston_legal_sha256 and not args.qt_build and not args.qt_legal_sha256) or
             (args.part=="widget" and args.qt_build and args.qt_legal_sha256 and not args.weston_build and not args.weston_legal_sha256),"exact artifact part and actual source model only")
        main(args)
    except (OSError,ValueError,KeyError,TypeError,subprocess.SubprocessError) as e:parser.exit(1,"Private bridge artifact link refused: "+str(e)+"\n")

