#!/usr/bin/env python3
"""Compile actual BananaFront ZIP reader and path helpers; never rename user content."""
import argparse
import os
from pathlib import Path
import subprocess
import tempfile
from zipfile import ZipFile, ZIP_STORED, ZIP_DEFLATED
p=argparse.ArgumentParser();p.add_argument("source",type=Path);a=p.parse_args()
source=a.source.resolve()
harness=r'''
#include <assert.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include "bf.h"
#include "unzip.h"
int main(int argc,char**argv) {
 assert(argc==3);char member[512],save[1100];size_t size=0;
 void *data=bf_unzip_first(argv[1],argv[2],member,sizeof member,&size);
 assert(data && size==12 && !memcmp(data,"fixture-data",12));free(data);
 bf_paths paths;bf_paths_init(&paths,argv[1],"core","/data/saves","/data/states","/data/screenshots","/data/bios","/data/saves/shared");
 bf_path_save(&paths,".srm",save,sizeof save);
 fwrite(member,1,strlen(member)+1,stdout);fwrite(save,1,strlen(save)+1,stdout);
}
'''
with tempfile.TemporaryDirectory(prefix="korean-bf-zip-") as td:
    d=Path(td);(d/"fixture.c").write_text(harness);exe=d/"fixture"
    subprocess.run(["cc","-D_GNU_SOURCE","-std=gnu11","-O2","-ffunction-sections","-fdata-sections",
                    "-I"+str(source),str(d/"fixture.c"),str(source/"unzip.c"),str(source/"util.c"),
                    "-Wl,--gc-sections","-lz","-o",str(exe)],check=True)
    for ext in ("gb","gbc","gba","nes","sfc","md","pce","ngp","ngc","ws","wsc"):
        for legacy,method in ((False,ZIP_DEFLATED),(True,ZIP_STORED),(True,ZIP_DEFLATED)):
            outer=d/(f"한글 게임 [번역판] '{ext}.ZIP")
            member=f"하위 폴더/한글 이름.{ext}" if not legacy else f"folder/ABCD EFGH.{ext}"
            with ZipFile(outer,"w",method) as z:z.writestr(member,b"fixture-data")
            expected=member.encode("utf-8")
            if legacy:
                legacy_name="한글 이름".encode("cp949")
                content=outer.read_bytes();assert content.count(b"ABCD EFGH")==2
                outer.write_bytes(content.replace(b"ABCD EFGH",legacy_name))
                expected=expected.replace(b"ABCD EFGH",legacy_name)
            before=outer.read_bytes()
            result=subprocess.check_output([exe,outer,ext])
            save=os.fsencode("/data/saves/shared/"+outer.stem+".srm")
            assert result==expected+b"\0"+save+b"\0"
            assert outer.read_bytes()==before
print("PASS actual BananaFront ZIP reader: 33 UTF-8/legacy CP949 stored/deflate members and exact Korean outer save paths")
