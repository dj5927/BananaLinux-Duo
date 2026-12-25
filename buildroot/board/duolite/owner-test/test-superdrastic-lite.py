#!/usr/bin/env python3
"""Synthetic storage tests and exact-source owner ack/rotation C fixture; no emulator execution."""
from unittest import mock
import ctypes, hashlib, importlib.machinery, importlib.util, os, pathlib, signal, stat, subprocess, sys, tempfile, unittest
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
    def test_private_config_reset(self):
        p=sd.prepare(self.data,self.rom,self.base);cfg=p/"config/drastic.cfg";cfg.write_bytes(b"changed")
        sd.prepare(self.data,self.rom,self.base);self.assertIn(b"enable_cheats = 0",cfg.read_bytes())
    def test_private_bios_mismatch(self):
        p=sd.prepare(self.data,self.rom,self.base);(p/"system/drastic_bios_arm7.bin").write_bytes(b"changed")
        with self.assertRaises(ValueError):sd.prepare(self.data,self.rom,self.base)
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
class Isolation(unittest.TestCase):
    cards=b" 3 [retroidpocketdu ]: Lite fixture\n"
    plain=b'pcm.!default { type asym playback.pcm { type plug slave { pcm "hw:3,1" format S16_LE channels 2 rate 48000 } } capture.pcm { type plug route_policy copy slave { pcm "hw:3,2" format S16_LE channels 1 rate 48000 } } }\nctl.!default { type hw card 3 }\n'
    nodes={"null":(1,3),"zero":(1,5),"random":(1,8),"urandom":(1,9),"input/event4":(13,68),"input/event7":(13,71),"snd/controlC3":(116,3),"snd/pcmC3D1p":(116,17)}
    def test_exact_payload(self):
        self.assertEqual(len(sd.PAYLOAD),8)
        self.assertEqual(sd.PAYLOAD["libsuperdrastic-owner-test.so"][1],"c4996e10bb444027bd8b219c5d5c868033e42ff061796f92c94b121e5e9e5a10")
        identity=(3,hashlib.sha256(b"abc").hexdigest())
        self.assertTrue(sd.digest_matches(b"abc",identity));self.assertFalse(sd.digest_matches(b"abd",identity));self.assertFalse(sd.digest_matches(b"abcd",identity))
    def test_routes(self):
        card,dev,route=sd.route_plan(self.plain,self.cards)
        self.assertEqual((card,dev),(3,1));self.assertIn(b'capture.pcm "null"',route);self.assertNotIn(b'hw:3,2',route)
        eq=b'pcm_type.banana_eq { lib "/usr/lib/alsa-lib/libasound_module_pcm_banana_eq.so" }\n'+self.plain.replace(b'pcm "hw:3,1"',b'pcm { type banana_eq slave.pcm "hw:3,0" }')
        self.assertEqual(sd.route_plan(eq,self.cards)[:2],(3,0))
        for bad in (self.plain.replace(b"hw:3,1",b"hw:3,2"),self.plain.replace(b"hw:3,2",b"hw:4,2"),self.plain.replace(b"card 3",b"card 4"),b'pcm.!default { type asym playback.pcm "null" capture.pcm "null" }\n',b'bluealsa',self.plain+b"unexpected"):
            with self.assertRaises(ValueError):sd.route_plan(bad,self.cards)
        with self.assertRaises(ValueError):sd.route_plan(self.plain,b" 3 [differentdevice ]: fixture\n")
    def test_roles(self):
        self.assertEqual(sd.role("touch","/sys/devices/4c80000.i2c/input/test"),"touch")
        self.assertEqual(sd.role("touch","/sys/devices/4a88000.i2c/input/test"),"")
        self.assertEqual(sd.role("touch","/sys/devices/4c80000.i2c-foreign/input/test"),"")
        self.assertEqual(sd.role("Retroid Pocket Duo Lite Gamepad","/sys/devices/platform/gamepad/input/test"),"pad")
        self.assertEqual(sd.role("foreign Gamepad","/sys/devices/platform/gamepad"),"")
    def test_device_types(self):
        from types import SimpleNamespace
        self.assertEqual(sd.char_id(SimpleNamespace(st_mode=stat.S_IFCHR,st_rdev=os.makedev(13,68)),13,68),(13,68))
        for mode,major,minor in ((stat.S_IFBLK,13,68),(stat.S_IFCHR,226,0),(stat.S_IFCHR,13,69),(stat.S_IFLNK,13,68)):
            with self.assertRaises(ValueError):sd.char_id(SimpleNamespace(st_mode=mode,st_rdev=os.makedev(major,minor)),13,68)
    def test_cgroup_rules(self):
        allowed=sd.rules(self.nodes);self.assertEqual(len(allowed),8)
        self.assertTrue(all(x.startswith("c ") and x.endswith(" rw") and "*" not in x for x in allowed))
        for key,value in (("dri/card0",(226,0)),("mmcblk0",(179,0)),("mem",(1,1)),("snd/pcmC3D2c",(116,18)),("input/event5",(13,69))):
            with self.assertRaises(ValueError):sd.rules({**self.nodes,key:value})
        with self.assertRaises(ValueError):sd.rules({**self.nodes,"null":(1,1)})
        with self.assertRaises(ValueError):sd.rules({k:v for k,v in self.nodes.items() if k!="snd/pcmC3D1p"}|{"snd/pcmC4D1p":(116,17)})
    def test_cgroup_unavailable_before_launch(self):
        with mock.patch.object(pathlib.Path,"read_text",return_value="#subsys_name hierarchy num_cgroups enabled\ndevices 0 1 0\n"), mock.patch.object(sd,"mount") as mount, mock.patch.object(sd.LIBC,"unshare") as unshare:
            with self.assertRaises(ValueError):
                with sd.device_cgroup(self.nodes):self.fail("unsafe group yielded")
            mount.assert_not_called();unshare.assert_not_called()
    def test_cgroup_unified_or_mismatch_before_launch(self):
        with tempfile.TemporaryDirectory() as td:
            loc=pathlib.Path(td)/"fake-cgroup";loc.mkdir()
            real_read=pathlib.Path.read_text;real_mkdir=pathlib.Path.mkdir;real_rmdir=pathlib.Path.rmdir
            def read(path,*args,**kwargs):
                if str(path)=="/proc/cgroups":return "devices 0 1 1\n"
                if str(path)=="/proc/self/cgroup":return "0::/\n" if unified else "4:devices:/\n"
                if path.name=="devices.list":return "a *:* rwm\n" # kernel refused exact deny
                return real_read(path,*args,**kwargs)
            def mkdir(path,*args,**kwargs):
                real_mkdir(path,*args,**kwargs)
                if path.name.startswith("owner-"):
                    for a in ("devices.deny","devices.allow","devices.list"):(path/a).touch()
            def rmdir(path,*args,**kwargs):
                if path.name.startswith("owner-"):
                    for child in path.iterdir():child.unlink()
                return real_rmdir(path,*args,**kwargs)
            for unified in (True,False):
                if not loc.exists():loc.mkdir()
                with mock.patch.object(pathlib.Path,"read_text",read),mock.patch.object(pathlib.Path,"mkdir",mkdir),mock.patch.object(pathlib.Path,"rmdir",rmdir),mock.patch.object(sd.tempfile,"mkdtemp",return_value=str(loc)),mock.patch.object(sd,"mount"),mock.patch.object(sd.LIBC,"unshare",return_value=0),mock.patch.object(sd.LIBC,"umount2",return_value=0):
                    with self.assertRaises(ValueError):
                        with sd.device_cgroup(self.nodes):self.fail("unsafe group yielded")
                self.assertFalse(loc.exists())
    def test_actual_bpf(self):
        program=sd.seccomp_program()
        def execute(nr,flags=0,arch=0xc00000b7):
            a=0;i=0;slots={0:nr,4:arch,16:flags}
            while 0<=i<len(program):
                code,jt,jf,k=program[i]
                if code==0x20:a=slots[k];i+=1
                elif code==0x15:i+=1+(jt if a==k else jf)
                elif code==0x45:i+=1+(jt if a&k else jf)
                elif code==0x06:return k
                else:raise AssertionError("Unknown BPF opcode")
            raise AssertionError("BPF escaped")
        for n in (33,39,40,41,51,97,104,105,106,117,142,264,265,268,270,271,273,280,282,425,428,429,430,431,432,438,442):
            self.assertEqual(execute(n),0x50001)
        self.assertEqual(execute(435),0x50026)
        self.assertEqual(execute(220,0x10000000),0x50001)
        self.assertEqual(execute(220,0x20000),0x50001)
        self.assertEqual(execute(220,0x003d0f00),0x7fff0000)
        self.assertEqual(execute(56),0x7fff0000) # openat, kernel devices controller gates device reopens
        self.assertEqual(execute(29),0x7fff0000) # ioctl, inherited reviewed native lease
        self.assertEqual(execute(56,arch=0xc000003e),0x80000000)
    def test_kernel_bpf_verifier(self):
        # Exact generated classic BPF reaches Linux kernel verifier. On this
        # x86 host the next syscall must be killed by the AArch64 arch guard.
        if os.uname().machine!="x86_64":self.skipTest("host arch verifier")
        pid=os.fork()
        if pid==0:
            class Filter(ctypes.Structure):_fields_=[("code",ctypes.c_ushort),("jt",ctypes.c_ubyte),("jf",ctypes.c_ubyte),("k",ctypes.c_uint32)]
            class Prog(ctypes.Structure):_fields_=[("len",ctypes.c_ushort),("filter",ctypes.POINTER(Filter))]
            libc=ctypes.CDLL(None,use_errno=True);entries=sd.seccomp_program()
            array=(Filter*len(entries))(*(Filter(*e) for e in entries));prog=Prog(len(entries),array)
            if libc.prctl(38,1,0,0,0):os._exit(2)
            if libc.prctl(22,2,ctypes.byref(prog),0,0):os._exit(3)
            os._exit(4)
        _,status=os.waitpid(pid,0)
        self.assertTrue(os.WIFSIGNALED(status));self.assertEqual(os.WTERMSIG(status),signal.SIGSYS)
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
def target_route_fixture(source):
    # Compile the actual pinned board route formatter, not a hand-typed
    # approximation of its ALSA configuration syntax.
    c=r"""
#include <stdio.h>
#include <stdlib.h>
#include <ctype.h>
#include <string.h>
#include "duolite-hardware.h"
int main(int argc,char **argv){
    if(argc!=2)return 1;
    int k=atoi(argv[1]);struct duo_route r={.card=3,.output=DUO_SPEAKER,.eq=0};
    if(k==1)r.eq=1;
    else if(k==2){r.output=DUO_HEADPHONES;r.eq=1;}
    else if(k==3){r.output=DUO_NO_CARD;r.card=-1;}
    else if(k==4){r.output=DUO_BLUEZ;strcpy(r.bt_mac,"00:11:22:33:44:55");}
    char conf[768],mixer[128];if(duo_format_route(&r,conf,sizeof conf,mixer,sizeof mixer))return 2;
    fputs(conf,stdout);return 0;
}
"""
    with tempfile.TemporaryDirectory() as td:
        p=pathlib.Path(td);(p/"route.c").write_text(c)
        subprocess.run(["cc","-O2","-I"+str(source/"system/bananad"),str(p/"route.c"),"-o",str(p/"route")],check=True)
        for k in range(5):
            conf=subprocess.check_output([str(p/"route"),str(k)])
            if k<3:
                card,dev,priv=sd.route_plan(conf,Isolation.cards)
                if (card,dev)!=(3,1 if k==2 else 0) or b'capture.pcm "null"' not in priv:raise AssertionError("Pinned native route mismatch")
            else:
                try:sd.route_plan(conf,Isolation.cards)
                except ValueError:pass
                else:raise AssertionError("Unsafe route admitted")
    print("PASS exact pinned native ALSA speaker/EQ/wired routes; absent/Bluetooth refused")
if __name__=="__main__":
    cfixture(pathlib.Path(sys.argv.pop(1)))
    if len(sys.argv)>1 and not sys.argv[1].startswith("-"):target_route_fixture(pathlib.Path(sys.argv.pop(1)))
    unittest.main()
