#!/usr/bin/env python3
"""Actual GBADS C raw transaction vs Lite RA/BF shared lock; synthetic only."""
import os,runpy,subprocess,sys,tempfile,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
SRC=ROOT/"system/rootfs/usr/libexec/banana"
G=runpy.run_path(str(SRC/"gba-save-lock.py"))
L=G["L"]
C=r'''
#define _GNU_SOURCE
#include "gbads-native-save-tx.h"
#include <stdio.h>
int main(int argc,char**argv){
 if(argc!=3)return 1;
 struct gbads_save_tx t;
 if(!gbads_tx_open(&t,argv[1]))return 69;
 if(!strcmp(argv[2],"hold")){puts("held");fflush(stdout);if(getchar()==EOF){gbads_tx_close(&t);return 2;}}
 else if(!strcmp(argv[2],"commit")){uint8_t b[512];memset(b,0xB7,sizeof b);if(!gbads_tx_commit(&t,b,sizeof b)){gbads_tx_close(&t);return 3;}}
 gbads_tx_close(&t);return 0;
}
'''
class Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.build=tempfile.TemporaryDirectory()
        p=Path(cls.build.name);(p/"fixture.c").write_text(C);cls.native=p/"fixture"
        subprocess.run(["cc","-std=gnu11","-O2","-I"+str(ROOT/"buildroot/board/duolite"),str(p/"fixture.c"),"-o",str(cls.native)],check=True)
    @classmethod
    def tearDownClass(cls):cls.build.cleanup()
    def setUp(self):
        self.t=tempfile.TemporaryDirectory();self.p=Path(self.t.name)
        self.data=self.p/"data";self.data.mkdir()
        self.d=G["directory"](self.data)
        self.card=self.d/"game.srm";self.raw=b"A"*512;self.card.write_bytes(self.raw)
    def tearDown(self):self.t.cleanup()
    def test_native_transaction_lock_and_release(self):
        fd=G["acquire"](self.d)
        try:
            self.assertGreaterEqual(fd,L["MIN_FD"])
            G["verify"](self.d,fd)
            self.assertEqual(subprocess.run([self.native,self.card,"commit"]).returncode,69)
            with self.assertRaises(BlockingIOError):G["acquire"](self.d)
            self.assertEqual(self.card.read_bytes(),self.raw)
        finally:os.close(fd)
        subprocess.run([self.native,self.card,"commit"],check=True)
        self.assertEqual(self.card.read_bytes(),b"\xB7"*512)
        fd=G["acquire"](self.d);os.close(fd)
        self.assertTrue((self.d/G["LOCK"]).is_file())
    def test_missing_folder_and_recovery_preserved(self):
        self.assertEqual(G["directory"](self.data),self.d)
        for name in G["RECOVERY"]:
            recovery=self.d/name;recovery.write_bytes(b"preserve")
            with self.assertRaises(ValueError):G["acquire"](self.d)
            self.assertEqual(recovery.read_bytes(),b"preserve")
            self.assertEqual(self.card.read_bytes(),self.raw)
            recovery.unlink()  # synthetic fixture only, not runtime helper
        fd=G["acquire"](self.d);os.close(fd)
    def test_wrong_lock_and_symlink_refused(self):
        gb=G["acquire"](self.d);os.close(gb)
        ps=L["acquire"](self.d)
        try:
            with self.assertRaises(ValueError):G["verify"](self.d,ps)
        finally:os.close(ps)
        lock=self.d/G["LOCK"];lock.unlink();outside=self.p/"untouched";outside.write_bytes(b"no write");lock.symlink_to(outside)
        with self.assertRaises(OSError):G["acquire"](self.d)
        self.assertEqual(outside.read_bytes(),b"no write")
        self.assertEqual(self.card.read_bytes(),self.raw)
    def test_exact_ra_to_bf_route_reuses_lock(self):
        ra=self.p/"run-retroarch";bf=self.p/"run-bananafront";helper=self.p/"gba-save-lock.py"
        board=self.p/"board";board.write_text("duolite\n")
        trace=self.p/"trace"
        (self.p/"ps1-save-lock.py").write_text((SRC/"ps1-save-lock.py").read_text())
        helper.write_text((SRC/"gba-save-lock.py").read_text().replace('Path("/data")',f'Path("{self.data}")')
            .replace("/etc/banana/board",str(board)).replace(G["RA"],str(ra)).replace(G["BF"],str(bf)))
        def block(file,start,end):
            s=(SRC/file).read_text();a=s.index(start);b=s.index(end,a)
            return s[a:b].replace("/usr/bin/python3",sys.executable).replace("/usr/libexec/banana/gba-save-lock.py",str(helper)).replace(G["RA"],str(ra)).replace(G["BF"],str(bf))
        ra_block=block("run-retroarch","# GBA's two admitted Lite", "# All Lite PS1")
        bf_block=block("run-bananafront","# The common runner already holds", 'if [ "$BF_DUO" = 1 ] && {')
        ra.write_text('#!/bin/sh\nDUO=1;MENU=0;DUO_REQ=${BANANA_DUO_MENU_HOST:-0};unset BANANA_DUO_MENU_HOST\n'
            'CORE="/usr/lib/libretro/$1"_libretro.so;ROM=$2\n'+ra_block+
            'printf "RA|%s|%s|%s\\n" "$BANANA_GBA_SAVE_LOCK_FD" "$DUO_REQ" "$ROM" >> "$TRACE"\n'
            'if [ "${BF_ROUTE:-1}" = 1 ];then BANANA_DUO_MENU_HOST="$DUO_REQ" exec "'+str(bf)+'" "$CORE" "$ROM";fi\n')
        bf.write_text('#!/bin/sh\nBF_DUO=1;CORE=$1;ROM=$2\n'+bf_block+
            'exec 3</dev/null;exec 4>/dev/null;exec 3>&-;exec 4>&-\n'
            'printf "BF|%s|%s|%s\\n" "$BANANA_GBA_SAVE_LOCK_FD" "${BANANA_DUO_MENU_HOST:-0}" "$ROM" >> "$TRACE"\n')
        for p in (ra,bf):p.chmod(0o755)
        env={**os.environ,"BANANA_SYSTEM":"gba","BANANA_DUO_MENU_HOST":"1","TRACE":str(trace)}
        env.pop(G["FD_ENV"],None)
        rom="한글 게임 '판.gba" # not opened
        for core in ("gpsp","mgba"):
            trace.unlink(missing_ok=True)
            subprocess.run([ra,core,rom],env=env,check=True)
            rows=[x.split("|") for x in trace.read_text().splitlines()]
            self.assertEqual([r[0] for r in rows],["RA","BF"])
            self.assertEqual(rows[0][1:],rows[1][1:])
            self.assertGreaterEqual(int(rows[0][1]),L["MIN_FD"])
            self.assertEqual(rows[0][2:],["1",rom])
            fd=G["acquire"](self.d);os.close(fd)  # whole chain exited
        trace.unlink()
        subprocess.run([bf,"/usr/lib/libretro/gpsp_libretro.so",rom],env=env,check=True)
        self.assertTrue(trace.read_text().startswith("BF|"))
        trace.unlink()
        proc=subprocess.Popen([self.native,self.card,"hold"],stdin=subprocess.PIPE,stdout=subprocess.PIPE,text=True)
        try:
            self.assertEqual(proc.stdout.readline().strip(),"held")
            self.assertEqual(subprocess.run([ra,"gpsp",rom],env=env).returncode,69)
            self.assertEqual(subprocess.run([bf,"/usr/lib/libretro/mgba_libretro.so",rom],env=env).returncode,69)
            self.assertFalse(trace.exists())
        finally:proc.communicate("x\n",timeout=3)
        self.assertEqual(proc.returncode,0)
        self.assertEqual(subprocess.run([ra,"foreign",rom],env=env).returncode,69)
        self.assertEqual(subprocess.run([bf,"/usr/lib/libretro/foreign_libretro.so",rom],env=env).returncode,69)
        self.assertEqual(self.card.read_bytes(),self.raw)
if __name__=="__main__":unittest.main()
