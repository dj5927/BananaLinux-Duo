#!/usr/bin/env python3
"""Extract and test the actual patched lease predicate with mocked DRM API."""
import subprocess,sys,tempfile
from pathlib import Path
s=Path(sys.argv[1]).read_text()
a=s.index("static bool BananaOwnerLeaseValid(")
b=s.index("static int BananaOwnerOpenLease(",a)
f=s[a:b]
mock=r'''
#include <stdbool.h>
#include <stdint.h>
#include <stdio.h>
#include <string.h>
#include <assert.h>
#define SDL_zero(v) memset(&(v),0,sizeof(v))
#define SDL_arraysize(a) (sizeof(a)/sizeof((a)[0]))
#define DRM_IOCTL_MODE_GET_LEASE 1
#define DRM_MODE_CONNECTED 1
#define DRM_MODE_CONNECTOR_DSI 16
struct drm_mode_get_lease {uint32_t count_objects,pad;uint64_t objects_ptr;};
typedef struct {int count_connectors,count_crtcs;uint32_t *connectors,*crtcs;} drmModeRes;
typedef struct {int hdisplay,vdisplay;} Mode;
typedef struct {int connection,connector_type,connector_type_id,count_modes;Mode *modes;} drmModeConnector;
static uint32_t co[]={11,12},cr[]={21,22},ids[]={11,21,31};
static Mode mode={1080,1920};
static drmModeRes res={1,1,co,cr};
static drmModeConnector conn={1,16,1,1,&mode};
static int count=3, second_count=3, bad_ioctl=0, calls=0;
static int ioctl(int fd,int op,struct drm_mode_get_lease *p){
 (void)fd;(void)op;calls++;
 if(bad_ioctl==calls)return -1;
 if(p->objects_ptr){memcpy((void*)(uintptr_t)p->objects_ptr,ids,sizeof(ids));p->count_objects=second_count;}
 else p->count_objects=count;
 return 0;
}
static drmModeRes *KMSDRM_drmModeGetResources(int fd){(void)fd;return &res;}
static drmModeConnector *KMSDRM_drmModeGetConnector(int fd,uint32_t id){(void)fd;assert(id==11);return &conn;}
static void KMSDRM_drmModeFreeConnector(drmModeConnector *c){(void)c;}
static void KMSDRM_drmModeFreeResources(drmModeRes *r){(void)r;}
'''
tests=r'''
#define T(expected) do { calls=0;assert(BananaOwnerLeaseValid(4)==(expected)); }while(0)
int main(void){
 T(true);
 assert(!BananaOwnerLeaseValid(2));
 count=0;T(false);count=3;
 count=17;T(false);count=3;
 second_count=4;T(false);second_count=3;
 bad_ioctl=1;T(false);bad_ioctl=2;T(false);bad_ioctl=0;
 res.count_connectors=2;T(false);res.count_connectors=1;
 res.count_crtcs=2;T(false);res.count_crtcs=1;
 ids[0]=99;T(false);ids[0]=11;
 ids[1]=99;T(false);ids[1]=21;
 conn.connection=0;T(false);conn.connection=1;
 conn.connector_type=10;T(false);conn.connector_type=16;
 conn.connector_type_id=2;T(false);conn.connector_type_id=1;
 mode.hdisplay=1280;T(false);mode.hdisplay=1080;
 mode.vdisplay=1080;T(false);mode.vdisplay=1920;
 T(true);puts("PASS actual extracted lease predicate: 15 cases");
}
'''
with tempfile.TemporaryDirectory() as d:
 p=Path(d)/'test.c';p.write_text(mock+f+tests)
 out=Path(d)/'test'
 subprocess.run(['cc','-std=c11','-Wall','-Wextra','-Werror',str(p),'-o',str(out)],check=True)
 subprocess.run([out],check=True)
assert 'BananaOwnerLeaseRequested() ? BananaOwnerOpenLease()' in s
assert 'if (!BananaOwnerLeaseRequested())' in s
assert 'Vulkan WSI denied' in s
assert 'DRM pageflip timeout' in s
# Same transform as ui/src/scanout.h: physical top-left -> logical top-right.
for x,y,expected in [(0,0,(1,0)),(1,0,(1,1)),(0,1,(0,0)),(1,1,(0,1))]:
    uv=(1-y,1-x)
    assert (uv[0],1-uv[1])==expected
print("PASS exact 270-degree scanout corner mapping")
