#!/usr/bin/env python3
"""Canonical metadata-only plan for inert PSP+PS2 or combined seven-SA root."""
import argparse,json,runpy,subprocess,sys
from pathlib import Path
HERE=Path(__file__).resolve().parent
g=runpy.run_path(str(HERE/'public-build-gate.py'));need=g['need'];canon=g['canon'];digest=g['digest']
FLAGS=('BR2_BANANA_DUOLITE_OWNER_CLEAN_ROOT','BR2_BANANA_DUOLITE_GPU_SA_DEV_INSTALL',
       'BR2_PACKAGE_BANANA_PPSSPP_SA202','BR2_PACKAGE_BANANA_PPSSPP_SA202_VULKAN','BR2_PACKAGE_BANANA_ARMSX2',
       'BR2_PACKAGE_BANANA_ARMSX2_SDL3_VULKAN','BR2_PACKAGE_BANANA_ARMSX2_SHADERC',
       'BR2_PACKAGE_BANANA_SDL3','BR2_PACKAGE_BANANA_SDL3_TTF','BR2_PACKAGE_VULKAN_LOADER',
       'BR2_PACKAGE_MESA3D_ADRENO','BR2_DOWNLOAD_FORCE_CHECK_HASHES')
FIVE=('BR2_PACKAGE_BANANADS','BR2_BANANA_DUOLITE_BANANADS_NATIVE_PILOT',
      'BR2_PACKAGE_DUO_EASYRPG_PLAYER',
      'BR2_PACKAGE_BANANA_KYUHACHI','BR2_PACKAGE_BANANA_GBADS','BR2_PACKAGE_BANANA_DUCKSTATION_LEGACY')
DENY=('BR2_PACKAGE_LIBRETRO_PPSSPP202','BR2_PACKAGE_FFMPEG_GPL','BR2_PACKAGE_FFMPEG_NONFREE',
      'BR2_PACKAGE_LINUX_FIRMWARE','BR2_PACKAGE_QCOM_ADRENO_FIRMWARE','BR2_PACKAGE_ROCKNIX_EXTRA_FIRMWARE',
      'BR2_PACKAGE_BANANA_NATIVE3DS','BR2_BANANA_DUOLITE_BANANADS_PACKAGE_ONLY')
ARMS_NAME='armsx2-28dba6071d25398032d830eda9ce3f675ac0e645-selected-source.tar'
ARMS_SHA='7be22824119ebe7509bb3ccbc6bb0545e7b10fba7d192331f488d8d71a195fd3'
def plan(src,br,config,info,cache,dl,seven):
    src,br,config,info,cache,dl=(Path(p).resolve(strict=True) for p in (src,br,config,info,cache,dl))
    need(subprocess.check_output(['git','-C',str(br),'rev-parse','HEAD']).decode().strip()==g['BUILDROOT'],'wrong pinned Buildroot')
    lines=set(config.read_text().splitlines())
    need(all(k+'=y' in lines for k in FLAGS+(FIVE if seven else ())) and not any(k+'=y' in lines for k in DENY),'unsafe/missing GPU SA development config')
    if not seven:need(not any(k+'=y' in lines for k in FIVE),'unexpected five-SA selection')
    else:
        expected={'bananads':True,'banana-kyuhachi':True,'duo-easyrpg-player':True,'banana-gbads':True,'banana-duckstation-legacy':True}
        actual=json.loads(info.read_text())
        need(all(actual[k]['install_target'] is wanted and actual[k]['install_staging'] is False and actual[k]['install_images'] is False for k,wanted in expected.items()),'unexpected seven-SA install profile')
    need(not any(cache.iterdir()) and not any(dl.iterdir()),'metadata must not fetch or populate archives')
    entries=json.loads(info.read_text());graph={};archives={}
    for k,v in sorted(entries.items()):
        need(g['TOKEN'].fullmatch(k),'bad package key')
        rows=[]
        for x in v.get('downloads',[]):
            n=x['source'];urls=x['uris'];sub=v.get('dl_dir')
            need(g['TOKEN'].fullmatch(n) and g['TOKEN'].fullmatch(sub) and n not in ('.','..') and sub not in ('.','..') and urls,'unsafe archive metadata')
            if len(urls)==1 and urls[0].startswith('local+'):
                local={'banana-ui':'ui','bananad':'system/bananad'}.get(k)
                need(local and Path(urls[0][6:]).resolve()==(src/local).resolve(),'unknown local source')
                rows.append({'source':n,'uris':['local:'+local],'sha256':None});continue
            if k=='banana-armsx2':
                need(n==ARMS_NAME and sub==k and urls==['file+file://'+cache.as_posix()],'unexpected ARMS cache origin')
                h=g['hash_declarations'](v,n,br,src);need(h==ARMS_SHA,'ARMS generated source pin changed')
                rec={'source':n,'uris':['derived:armsx2-reviewed-filtered-source'],'sha256':h}
            elif any(u.startswith(('file+','file://')) for u in urls):
                rec=g['repo_file_download'](k,n,sub,urls,v,br,src)
            else:
                for u in urls:
                    if seven and k=='bananads' and u=='wget+https://github.com/Bananalinux/SuperDrastic/archive':g['origin'](u[5:])
                    else:g['origin'](u)
                rec={'source':n,'uris':urls,'sha256':g['hash_declarations'](v,n,br,src)}
            key=sub+'/'+n;need(key not in archives or archives[key]==rec['sha256'],'conflicting exact archive hash')
            archives[key]=rec['sha256'];rows.append(rec)
        graph[k]={'version':v.get('version'),'licenses':v.get('licenses'),'license_files':v.get('license_files',[]),
                  'redistributable':v.get('redistributable'),'dl_dir':v.get('dl_dir'),
                  'dependencies':sorted(v.get('dependencies',[])),'downloads':rows}
    need(set(('banana-ppsspp-sa202','banana-armsx2','banana-sdl3','banana-sdl3-ttf','vulkan-loader','mesa3d-adreno'))<=set(entries),'incomplete actual package graph')
    for k in ('banana-ppsspp-sa202','banana-armsx2'):
        need(entries[k]['install_target'] is True and entries[k]['install_staging'] is False,'unexpected engine install scope')
    for k in ('banana-sdl3','banana-sdl3-ttf','vulkan-loader','mesa3d-adreno'):
        need(entries[k]['install_target'] is True and entries[k]['install_staging'] is True,'missing target loader library')
    need(entries['banana-armsx2-shaderc']['install_target'] is True and entries['banana-armsx2-shaderc']['install_staging'] is True,'missing staged static shaderc and target notices')
    result={'scope':'metadata-only; no compile, legal or runtime authorization','profile':'seven-sa' if seven else 'gpu-sa-only',
            'package_count':len(graph),'download_count':len(archives),'graph_sha256':digest(canon(graph)),
            'contains_host_cmake': 'host-cmake' in graph,'graph':graph}
    return result
if __name__=='__main__':
    ap=argparse.ArgumentParser();ap.add_argument('source');ap.add_argument('buildroot');ap.add_argument('config');ap.add_argument('show_info');ap.add_argument('cache');ap.add_argument('dl');ap.add_argument('--seven',action='store_true')
    a=ap.parse_args()
    try:print(canon(plan(a.source,a.buildroot,a.config,a.show_info,a.cache,a.dl,a.seven)).decode())
    except (OSError,ValueError,KeyError,subprocess.SubprocessError) as e:raise SystemExit(str(e))
