#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Extract and compile actual exact patched function bodies in a bounded mock."""
import pathlib, re, subprocess, tempfile, sys
src=pathlib.Path(sys.argv[1])/"yabause/src"
def extract(text,name):
    m=re.search(r"(?m)^(?:static [^\n]+\n)?(?:static (?:INLINE )?[^\n]+ |void FASTCALL )?"+name+r"\([^;]*?\)\s*\{",text)
    if not m: raise ValueError(name)
    pos=m.end(); depth=1
    while depth:
        depth += (text[pos]=="{")-(text[pos]=="}"); pos+=1
    return text[m.start():pos]
v=(src/"vdp2.c").read_text()
s=(src/"scsp.c").read_text()
names=["Vdp2ColorRamStoreByte","Vdp2ColorRamStoreWord","Vdp2ColorRamWriteByte","Vdp2ColorRamWriteWord","Vdp2ColorRamWriteLong"]
# exact code under mock memory operations, test writes/palette dirty and DSP routing
mock=r'''
#include <stdint.h>
#include <assert.h>
#include <string.h>
#include <stdio.h>
typedef uint8_t u8;typedef uint16_t u16;typedef uint32_t u32;typedef int32_t s32;
#define FASTCALL
#define INLINE inline
static u8 ram[4096];static u8 *Vdp2ColorRam=ram;static int vdp2_cram_changed;static unsigned dirty;
static struct {int ColorMode;} Vdp2Internal;
#define VDP2_CRAM_VCHG(a) (dirty|=1u<<((a)>>11))
static u8 T2ReadByte(u8*p,u32 a){return p[a];}
static void T2WriteByte(u8*p,u32 a,u8 x){p[a]=x;}
static u16 T2ReadWord(u8*p,u32 a){return ((u16)p[a]<<8)|p[a+1];}
static void T2WriteWord(u8*p,u32 a,u16 x){p[a]=x>>8;p[a+1]=x;}
static u32 T2ReadLong(u8*p,u32 a){return ((u32)T2ReadWord(p,a)<<16)|T2ReadWord(p,a+2);}
static void T2WriteLong(u8*p,u32 a,u32 x){T2WriteWord(p,a,x>>16);T2WriteWord(p,a+2,x);}
static int scsp_accurate_dsp,active_prog,reads,fast,dsp,output;
static unsigned get_mpro(int i){++reads;return (i==127 && active_prog);}
static struct{unsigned(*get_mpro)(int);}dsp_inf={get_mpro};
static void scsp_update_slots(s32*a,s32*b,u32 l){(void)a;(void)b;(void)l;++fast;}
static void scsp_update_dsp_slots(s32*a,s32*b,u32 l,u32 n,u32 p){(void)a;(void)b;(void)l;(void)n;(void)p;++dsp;}
static void scsp_mix_output(s32*a,s32*b,u32 l,u32 n,u32 p,int d){(void)a;(void)b;(void)l;(void)n;(void)p;output=d;}
'''
test=r'''
int main(void){
 Vdp2Internal.ColorMode=0;
 Vdp2ColorRamWriteLong(0x7fe,0x11223344);
 assert(T2ReadWord(ram,0x7fe)==0x1122 && T2ReadWord(ram,0xffe)==0x1122);
 assert(T2ReadWord(ram,0)==0x3344 && T2ReadWord(ram,0x800)==0x3344);
 assert(dirty==3 && vdp2_cram_changed==3);
 Vdp2ColorRamWriteByte(0x888,0x77);assert(ram[0x88]==0x77&&ram[0x888]==0x77);
 dirty=0;vdp2_cram_changed=0;Vdp2ColorRamWriteByte(0x88,0x77);assert(!dirty&&!vdp2_cram_changed);
 Vdp2Internal.ColorMode=1;Vdp2ColorRamWriteWord(0x800,0x9999);assert(T2ReadWord(ram,0)==0x3344&&T2ReadWord(ram,0x800)==0x9999);
 Vdp2Internal.ColorMode=2;Vdp2ColorRamWriteLong(0xffe,0x12345678);assert(T2ReadWord(ram,0xffe)==0x1234&&T2ReadWord(ram,0)==0x5678);
 s32 l=0,r=0;active_prog=1;scsp_render(&l,&r,1,0,0);assert(reads==0&&fast==1&&!dsp&&!output);
 scsp_accurate_dsp=1;active_prog=0;scsp_render(&l,&r,1,0,0);assert(reads==128&&fast==2&&!dsp&&!output);
 active_prog=1;scsp_render(&l,&r,1,0,0);assert(reads==256&&fast==2&&dsp==1&&output);
 puts("PASS CRAM mirror, bank modes/wrap/dirty, DSP default/no program/active selection");
}
'''
with tempfile.TemporaryDirectory() as d:
    p=pathlib.Path(d)
    (p/"mock.c").write_text(mock+"\n".join(extract(v,n) for n in names)+"\n"+extract(s,"scsp_render")+test)
    subprocess.run(["cc","-O2","-Wall","-Wextra","-Werror","-fsanitize=undefined",str(p/"mock.c"),"-o",str(p/"test")],check=True)
    subprocess.run([str(p/"test")],check=True)
