#!/usr/bin/env python3
"""Synthetic storage tests and exact-source owner ack/rotation C fixture; no emulator execution."""
import importlib.machinery, importlib.util, pathlib, subprocess, sys, tempfile, unittest
HERE=pathlib.Path(__file__).parent
loader=importlib.machinery.SourceFileLoader("sd",str(HERE/"run-superdrastic-lite-test"))
spec=importlib.util.spec_from_loader(loader.name,loader);sd=importlib.util.module_from_spec(spec);loader.exec_module(sd)
class Storage(unittest.TestCase):
    def setUp(self):
        self.t=tempfile.TemporaryDirectory();self.data=pathlib.Path(self.t.name)/"data";self.shelf=self.data/"roms/nds";self.shelf.mkdir(parents=True)
        self.rom=self.shelf/"demo.nds";self.rom.write_bytes(bytes(512))
        self.base=pathlib.Path(self.t.name)/"payload"
        for a in sd.FILES:
            p=self.base/a;p.parent.mkdir(parents=True,exist_ok=True)
            p.write_bytes(b"enable_cheats = 1\nhires_3d = 1\nscreen_swap = 1\nscreen_orientation = 0\n" if a.endswith(".cfg") else b"fixture")
    def tearDown(self):self.t.cleanup()
    def test_private(self):
        canonical=self.data/"drastic/backup";canonical.mkdir(parents=True);save=canonical/"demo.dsv";save.write_bytes(b"unchanged")
        p=sd.prepare(self.data,self.rom,self.base);self.assertTrue(p.is_relative_to(self.data/sd.REL));self.assertIn(b"enable_cheats = 0", (p/"config/drastic.cfg").read_bytes());self.assertEqual(save.read_bytes(),b"unchanged")
    def test_dsi(self):
        p=bytearray(512);p[0x12]=3;self.rom.write_bytes(p)
        with self.assertRaises(ValueError):sd.admit(self.data,self.rom)
    def test_alias(self):
        (self.shelf/"demo.zip").write_bytes(b"fixture")
        with self.assertRaises(ValueError):sd.admit(self.data,self.rom)
    def test_link(self):
        p=self.shelf/"other.nds";p.symlink_to(self.rom)
        with self.assertRaises(ValueError):sd.admit(self.data,p)
    def test_private_symlink(self):
        p=sd.prepare(self.data,self.rom,self.base);(p/"escape").symlink_to(self.rom)
        with self.assertRaises(ValueError):sd.prepare(self.data,self.rom,self.base)
def cfixture(src):
    inc=(src/"src/owner-test.inc").read_text()
    ack=inc[inc.index("static void owner_ack("):inc.index("static void owner_commit(")]
    scale=inc[inc.index("static void owner_scale("):inc.index("static void owner_present(")]
    c=r"""
#include <stdint.h>
#include <stdlib.h>
#include <stddef.h>
#include <string.h>
#include <stdio.h>
#include <poll.h>
#include <unistd.h>
#include <errno.h>
#include <assert.h>
#include <setjmp.h>
typedef struct {uint32_t w,h,pitch;uint64_t size;void *map;} dbuf;
struct drm_event_vblank {struct{uint32_t type,length;}base;uint64_t user_data;uint32_t tv_sec,tv_usec,sequence,crtc_id;};
#define DRM_EVENT_FLIP_COMPLETE 2
static struct{uint32_t crtc;}P[2]={{10},{20}};
static int fd;static uintptr_t owner_token=21;static jmp_buf fail;
static void owner_fail(const char *why){(void)why;longjmp(fail,1);}
static long long now_us(void){return 100;}
static struct drm_event_vblank events[2];static int count,poll_result=1;
static int fake_poll(struct pollfd *q,nfds_t n,int t){(void)n;(void)t;q->revents=POLLIN;return poll_result;}
static ssize_t fake_read(int f,void *out,size_t n){(void)f;(void)n;memcpy(out,events,count*sizeof(*events));return count*sizeof(*events);}
#define poll fake_poll
#define read fake_read
"""+ack+scale+r"""
int main(void){
    events[0]=(struct drm_event_vblank){{2,sizeof(events[0])},21,0,0,0,10};events[1]=events[0];events[1].crtc_id=20;count=2;
    if(setjmp(fail))return 1;owner_ack(3);
    events[1].crtc_id=10;if(!setjmp(fail)){owner_ack(3);return 2;}events[1].crtc_id=20;
    events[1].user_data=20;if(!setjmp(fail)){owner_ack(3);return 3;}events[1].user_data=21;
    poll_result=0;if(!setjmp(fail)){owner_ack(3);return 4;}
    uint32_t src[]={0x110000,0x002200,0x000033,0xabcdef};uint32_t upper[6*4],bottom[4*4];memset(upper,0xff,sizeof upper);
    dbuf in={2,2,8,sizeof src,src},out={4,6,16,sizeof upper,upper};owner_scale(&out,&in,0,1);
    if(upper[0]!=0||upper[5*4]!=0||upper[4*4]!=0x110000||upper[1*4]!=0x002200||upper[4*4+3]!=0x000033||upper[1*4+3]!=0xabcdef)return 5;
    uint16_t menu[]={0xf800,0x07e0,0x001f,0xffff};in=(dbuf){2,2,4,sizeof menu,menu};out=(dbuf){4,4,16,sizeof bottom,bottom};owner_scale(&out,&in,1,0);
    if(bottom[0]!=0xf80000||bottom[3]!=0x00fc00||bottom[12]!=0x0000f8||bottom[15]!=0xf8fcf8)return 6;
    puts("PASS exact-source dual CRTC ACK, refused/duplicate/stale ACK, rotated frame and RGB565");return 0;
}
"""
    with tempfile.TemporaryDirectory() as td:
        p=pathlib.Path(td);(p/"test.c").write_text(c);subprocess.run(["cc","-O2",str(p/"test.c"),"-o",str(p/"test")],check=True);subprocess.run([str(p/"test")],check=True)
if __name__=="__main__":
    cfixture(pathlib.Path(sys.argv.pop(1)));unittest.main()
