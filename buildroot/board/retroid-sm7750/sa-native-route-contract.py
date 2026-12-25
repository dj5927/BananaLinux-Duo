#!/usr/bin/env python3
"""Source-only per-model SA adapter requirements; never an activation gate."""
MODELS={
 "retroid-duo":{"fdt_model":"Retroid Pocket Duo","compatible":("retroidpocket,duo","qcom,eliza"),"top_touch":("i2c8","focaltech,ft5452"),"bottom_touch":("i2c6","focaltech,ft5452"),"refresh":(60,120),"release_scope":"retroid-duo-rgds-v1"},
 "retroid-duo-lite-plus":{"fdt_model":"Retroid Pocket Duo Lite Plus","compatible":("retroidpocket,duo-lite-plus","retroidpocket,duo","qcom,eliza"),"top_touch":("i2c8","himax,hx83112a"),"bottom_touch":("i2c6","focaltech,ft5452"),"refresh":(60,),"release_scope":"retroid-duo-lite-plus-rgds-v1"}
}
TOP=("DSI-1",1080,1920,270,1920,1080)
BOTTOM=("DSI-2",1280,960,0,1280,960)
ROUTES={"ppsspp":"sdl3-top-lease","armsx2":"sdl3-top-lease","bananads":"native-dual-lease","gbads":"native-dual-lease","superdrastic-companion":"source-companion-only-no-engine","easyrpg":"sdl2-top-lease","kyuhachi":"sdl2-top-lease","duckstation-legacy":"sdl2-top-lease","pirry":"native-top-lease","fbneo":"libretro-top-lease","flycast2021-offline":"libretro-top-lease"}
def need(x,msg):
    if not x:raise ValueError(msg)
def plan(model,selection,fdt_model,compatible,top,bottom,top_touch,bottom_touch,refresh,engine,controller,physical_qualified=False,full_card_master=False):
    """Synthetic/advisory requirements only: no files, devices, env or launch."""
    need(model in MODELS and selection==model,"unknown/wrong explicit model selection")
    d=MODELS[model]
    need(fdt_model==d["fdt_model"] and tuple(compatible)==d["compatible"],"wrong exact model FDT")
    need(tuple(top)==TOP and tuple(bottom)==BOTTOM,"foreign or mismatched panel/rotation/geometry")
    need(tuple(top_touch)==d["top_touch"] and tuple(bottom_touch)==d["bottom_touch"],"cross-model touch identity")
    need(refresh in d["refresh"],"unqualified refresh for exact model")
    need(engine in ROUTES and tuple(controller)==("2022","3001"),"unknown source route/controller reference")
    need(physical_qualified is False and full_card_master is False,"source witness is not physical or DRM master admission")
    return {"model":model,"release_scope":d["release_scope"],"route_requirement":ROUTES[engine],"top":TOP,"bottom":BOTTOM,"refresh":refresh,"top_touch":d["top_touch"],"bottom_touch":d["bottom_touch"],"controller_is_model_identifier":False,"physical_qualified":False,"runtime_admitted":False,"full_card_master_admitted":False,"bootable":False,"ota_ready":False}
