#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-only
"""Compile actual validator + extracted local identity guard; synthetic media only."""
from pathlib import Path
import subprocess,sys,tempfile
src=Path(sys.argv[1]).resolve()
text=(src/"mednafen/cdrom/CDAccess_Image.c").read_text()
identity=text[text.index("static bool duo_iso_local_identity("):text.index("static bool duo_iso_stream_read(")]
c=r"""
#define _GNU_SOURCE
#include <assert.h>
#include <stdio.h>
#include <stdlib.h>
#include <sys/stat.h>
#include <unistd.h>
#include <time.h>
#include "duolite_iso_validate.h"
"""+identity+r"""
struct medium {uint8_t *p;size_t size;size_t fail;size_t scanned;unsigned chunks;};
static bool read_at(void *ctx,uint64_t at,uint8_t *out,size_t n){
   struct medium *m=ctx;
   if(at>m->size||n>m->size-at||(m->fail&&at<=m->fail&&m->fail<at+n))return false;
   memcpy(out,m->p+at,n);
   if(n>=DUO_ISO_RAW){m->chunks++;m->scanned+=n;}
   return true;
}
static void set_header(uint8_t *p,unsigned lba){
   unsigned msf=lba+150;memcpy(p,duo_iso_sync,sizeof(duo_iso_sync));
   p[12]=duo_iso_bcd(msf/(60u*75u));p[13]=duo_iso_bcd((msf/75u)%60u);
   p[14]=duo_iso_bcd(msf%75u);p[15]=1;
}
static struct medium raw(unsigned n){
   struct medium m={calloc(n,DUO_ISO_RAW),n*DUO_ISO_RAW,0,0,0};
   assert(m.p);for(unsigned i=0;i<n;i++)set_header(m.p+i*DUO_ISO_RAW,i);
   memcpy(m.p+DUO_ISO_RAW+16+32,"PC Engine CD-ROM SYSTEM",23);
   return m;
}
static struct medium cooked(unsigned n){
   struct medium m={calloc(n,DUO_ISO_COOKED),n*DUO_ISO_COOKED,0,0,0};
   assert(m.p);memcpy(m.p+DUO_ISO_COOKED+32,"PC Engine CD-ROM SYSTEM",23);return m;
}
int main(void){
   uint32_t bad=0;
   struct medium m=raw(300);
   m.p[257*DUO_ISO_RAW+32]=0x71;
   assert(duo_iso_validate(read_at,&m,m.size,&bad)==DUO_ISO_2352);
   assert(m.scanned==m.size&&m.chunks==3&&m.p[257*DUO_ISO_RAW+32]==0x71);
   m.p[299*DUO_ISO_RAW+15]=2;
   assert(duo_iso_validate(read_at,&m,m.size,&bad)==DUO_ISO_MODE2&&bad==299);
   m.p[299*DUO_ISO_RAW+15]=1;
   m.p[129*DUO_ISO_RAW]=7;
   assert(duo_iso_validate(read_at,&m,m.size,&bad)==DUO_ISO_MIXED&&bad==129);
   m.p[129*DUO_ISO_RAW]=0;
   m.p[128*DUO_ISO_RAW+13]=0x7a;
   assert(duo_iso_validate(read_at,&m,m.size,&bad)==DUO_ISO_MIXED&&bad==128);
   set_header(m.p+128*DUO_ISO_RAW,128);
   m.p[200*DUO_ISO_RAW+2068]=1;
   assert(duo_iso_validate(read_at,&m,m.size,&bad)==DUO_ISO_MIXED&&bad==200);
   m.p[200*DUO_ISO_RAW+2068]=0;
   m.p[15]=2;assert(duo_iso_validate(read_at,&m,m.size,&bad)==DUO_ISO_MODE2);
   m.p[15]=1;m.p[13]=0;
   assert(duo_iso_validate(read_at,&m,m.size,&bad)==DUO_ISO_MIXED&&bad==0);
   set_header(m.p,0);m.fail=299*DUO_ISO_RAW+200;
   assert(duo_iso_validate(read_at,&m,m.size,&bad)==DUO_ISO_IO&&bad==256);
   m.fail=0;
   assert(duo_iso_validate(read_at,&m,m.size-1,&bad)==DUO_ISO_BAD_SIZE);
   memset(m.p+DUO_ISO_RAW+16+32,0,23);
   assert(duo_iso_validate(read_at,&m,m.size,&bad)==DUO_ISO_NO_ID);
   memcpy(m.p+16*DUO_ISO_RAW+16,"\1CD001\1",7);
   assert(duo_iso_validate(read_at,&m,m.size,&bad)==DUO_ISO_2352);
   free(m.p);
   m=raw(128);assert(m.size%DUO_ISO_COOKED==0);
   memcpy(m.p+DUO_ISO_COOKED+32,"PC Engine CD-ROM SYSTEM",23);
   assert(duo_iso_validate(read_at,&m,m.size,&bad)==DUO_ISO_AMBIGUOUS);
   free(m.p);
   m=cooked(17);
   assert(duo_iso_validate(read_at,&m,m.size,&bad)==DUO_ISO_2048);
   memset(m.p+DUO_ISO_COOKED+32,0,23);
   memcpy(m.p+16*DUO_ISO_COOKED,"\1CD001\1",7);
   assert(duo_iso_validate(read_at,&m,m.size,&bad)==DUO_ISO_2048);
   free(m.p);
   m=cooked(147);assert(m.size%DUO_ISO_RAW==0);
   assert(duo_iso_validate(read_at,&m,m.size,&bad)==DUO_ISO_2048);
   set_header(m.p+100*DUO_ISO_RAW,100);
   assert(duo_iso_validate(read_at,&m,m.size,&bad)==DUO_ISO_AMBIGUOUS&&bad==100);
   free(m.p);
   assert(duo_iso_validate(read_at,&m,((uint64_t)DUO_ISO_MAX_SECTORS+1)*DUO_ISO_RAW,&bad)==DUO_ISO_BAD_SIZE);
   char dir[]="/tmp/duo-iso-test-XXXXXX";assert(mkdtemp(dir));
   char orig[512],alias[512],sub[512],parent[512],via[512];
   snprintf(orig,sizeof orig,"%s/disc.iso",dir);snprintf(alias,sizeof alias,"%s/alias.iso",dir);
   snprintf(sub,sizeof sub,"%s/sub",dir);snprintf(parent,sizeof parent,"%s/parent",dir);snprintf(via,sizeof via,"%s/parent/disc.iso",dir);
   FILE *f=fopen(orig,"wb");assert(f);uint8_t zero[4096]={0};assert(fwrite(zero,1,sizeof zero,f)==sizeof zero);fclose(f);
   struct stat a,b;assert(duo_iso_local_identity(orig,&a));
   assert(symlink(orig,alias)==0);assert(!duo_iso_local_identity(alias,&b));unlink(alias);
   assert(link(orig,alias)==0);assert(!duo_iso_local_identity(orig,&b));assert(!duo_iso_local_identity(alias,&b));unlink(alias);
   assert(symlink(dir,parent)==0);assert(!duo_iso_local_identity(via,&b));unlink(parent);
   assert(!duo_iso_local_identity("disc.iso",&b));
   assert(duo_iso_local_identity(orig,&b));
   /* Capture a stable baseline after unlink changed ctime. */
   a=b;assert(duo_iso_same_identity(&a,&b));
   f=fopen(orig,"ab");assert(f);fputc(0,f);fclose(f);
   assert(duo_iso_local_identity(orig,&b)&&!duo_iso_same_identity(&a,&b));
   unlink(orig);rmdir(dir);
   puts("PASS raw MODE1/cooked PCE & ISO9660, whole-sector scan, mixed/audio/MODE2/BCD/reserved/short/truncated/ambiguous rejects, alias/change refusal");
   return 0;
}
"""
with tempfile.TemporaryDirectory() as td:
    p=Path(td);(p/"test.c").write_text(c)
    subprocess.run(["cc","-O2","-Wall","-Wextra","-Werror","-I"+str(src/"mednafen/cdrom"),str(p/"test.c"),"-o",str(p/"test")],check=True)
    subprocess.run([str(p/"test")],check=True)
