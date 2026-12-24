#!/usr/bin/env python3
"""Synthetic PS1 shared-lock/transaction tests. No ROM, engine or /data access."""
import importlib.util
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SRC = ROOT/"system/rootfs/usr/libexec/banana"
def module(path, name):
    spec=importlib.util.spec_from_file_location(name,path)
    m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
    return m
L=module(SRC/"ps1-save-lock.py","ps1_lock")
T=module(ROOT/"buildroot/board/duolite/duckstation-legacy/ps1-shared-transaction-future.py","ps1_tx")

class SharedLockTests(unittest.TestCase):
    def setUp(self):
        self.t=tempfile.TemporaryDirectory()
        self.root=Path(self.t.name)/"data/saves/psx";self.root.mkdir(parents=True)
        self.raw=b"MC"+b"\0"*(T.SIZE-2)
        self.card=self.root/"game.srm";self.card.write_bytes(self.raw)
    def tearDown(self):
        self.t.cleanup()
    def test_shared_exclusion_and_commit(self):
        fd=L.acquire(self.root)
        try:
            self.assertGreaterEqual(fd,L.MIN_FD)
            L.verify(self.root,fd)
            with self.assertRaises(BlockingIOError):
                with T.SharedPSXCard(self.root,self.card.name):pass
            with self.assertRaises(BlockingIOError):L.acquire(self.root)
            self.assertEqual(self.card.read_bytes(),self.raw)
        finally:os.close(fd)
        work=self.root/"staged.mcd"
        with T.SharedPSXCard(self.root,self.card.name) as tx:
            with self.assertRaises(BlockingIOError):L.acquire(self.root)
            tx.stage(work)
            next=self.raw[:-1]+b"B";work.write_bytes(next)
            self.assertEqual(tx.commit(work,owner_orderly_exit=True,owner_saved_confirmed=True),"committed")
        self.assertEqual(self.card.read_bytes(),next)
        # Existing lock persists; next engine may safely reopen.
        fd=L.acquire(self.root);os.close(fd)
        self.assertTrue((self.root/L.LOCK).is_file())
    def test_malformed_lock_path_denied(self):
        link=self.root/L.LOCK;outside=self.root.parent/"outside";outside.write_bytes(b"untouched")
        link.symlink_to(outside)
        with self.assertRaises(OSError):L.acquire(self.root)
        self.assertEqual(outside.read_bytes(),b"untouched")
        link.unlink();link.write_bytes(b"nonempty")
        with self.assertRaises(ValueError):L.acquire(self.root)
        self.assertEqual(link.read_bytes(),b"nonempty")
        symlinkroot=self.root.parent/"alias";symlinkroot.symlink_to(self.root,target_is_directory=True)
        with self.assertRaises(OSError):L.acquire(symlinkroot)
    def test_stale_fd_refused(self):
        fd=L.acquire(self.root)
        try:
            lock=self.root/L.LOCK;lock.rename(self.root/"old-lock");lock.touch()
            with self.assertRaises(ValueError):L.verify(self.root,fd)
        finally:os.close(fd)
        self.assertEqual(self.card.read_bytes(),self.raw)
    def test_inherited_fd_survives_stdio_fifo_reuse(self):
        fd=L.acquire(self.root)
        try:
            code=("import importlib.util,sys; s=importlib.util.spec_from_file_location('lock',sys.argv[1]);"
                  "m=importlib.util.module_from_spec(s);s.loader.exec_module(m);m.verify(sys.argv[2],int(sys.argv[3]))")
            # Existing launcher opens 3/4; high lock FD must survive both.
            subprocess.run(["/bin/sh","-ec","exec 3</dev/null; exec 4>/dev/null; exec 3>&-; exec 4>&-; exec \"$@\"","_",
                sys.executable,"-B","-c",code,str(SRC/"ps1-save-lock.py"),str(self.root),str(fd)],
                pass_fds=(fd,),check=True)
            with self.assertRaises(BlockingIOError):L.acquire(self.root)
        finally:os.close(fd)
    def test_same_second_external_conflict(self):
        work=self.root/"staged.mcd"
        with T.SharedPSXCard(self.root,self.card.name) as tx:
            tx.stage(work);work.write_bytes(self.raw[:-1]+b"A")
            old=self.card.stat()
            self.card.write_bytes(self.raw[:-1]+b"B")
            os.utime(self.card,ns=(old.st_atime_ns,old.st_mtime_ns))
            with self.assertRaises(ValueError):
                tx.commit(work,owner_orderly_exit=True,owner_saved_confirmed=True)
        self.assertEqual(self.card.read_bytes(),self.raw[:-1]+b"B")
        self.assertEqual(work.read_bytes(),self.raw[:-1]+b"A")
    def test_real_route_reexec_block(self):
        # Execute the exact shell block with only immutable fixture path roots
        # replaced, and the actual helper's CLI in the same fixture.
        fixture=Path(self.t.name);launcher=fixture/"run-retroarch";helper=fixture/"ps1-save-lock.py"
        board=fixture/"board";board.write_text("duolite\n")
        marker=fixture/"receipt"
        helper.write_text((SRC/"ps1-save-lock.py").read_text().replace(L.LAUNCHER,str(launcher))
             .replace("/etc/banana/board",str(board)).replace("/data/saves/psx",str(self.root)))
        s=(SRC/"run-retroarch").read_text()
        a=s.index("# All Lite PS1 cores must retain");b=s.index('if [ "$DUO" = 1 ] && [ "$MENU" = 0 ]; then\n    # A broken',a)
        block=s[a:b].replace("/usr/bin/python3",sys.executable).replace("/usr/libexec/banana/ps1-save-lock.py",str(helper)).replace(L.LAUNCHER,str(launcher))
        launcher.write_text('#!/bin/sh\nDUO=1; MENU=0; DUO_REQ=${BANANA_DUO_MENU_HOST:-0}; unset BANANA_DUO_MENU_HOST\n'
             'CORE="/usr/lib/libretro/$1"_libretro.so; ROM=$2\n'+block+
             'exec 3</dev/null; exec 4>/dev/null; exec 3>&-; exec 4>&-\n'
             'printf "%s|%s|%s\\n" "$DUO_REQ" "$BANANA_PSX_SAVE_LOCK_FD" "$ROM" > "$RECEIPT"\n')
        launcher.chmod(0o755)
        rom="게임 (한글) '판.cue"  # not opened by the lock
        env={**os.environ,"BANANA_SYSTEM":"psx","BANANA_DUO_MENU_HOST":"1","RECEIPT":str(marker)}
        env.pop(L.FD_ENV,None)
        for core in L.CORES:
            child=subprocess.run([launcher,core,rom],env=env)
            self.assertEqual(child.returncode,0)
            owner,fd,name=marker.read_text().strip().split("|")
            self.assertEqual((owner,name),("1",rom));self.assertGreaterEqual(int(fd),L.MIN_FD)
        marker.unlink()
        fd=L.acquire(self.root)
        try:
            denied=subprocess.run([launcher,"pcsx_rearmed",rom],env=env)
            self.assertEqual(denied.returncode,69);self.assertFalse(marker.exists())
        finally:os.close(fd)
        for core,system in (("pcsx_rearmed",""),("swanstation","gba"),("foreign","psx")):
            self.assertEqual(subprocess.run([launcher,core,rom],env={**env,"BANANA_SYSTEM":system}).returncode,69)
        self.assertFalse(marker.exists())
        self.assertEqual(self.card.read_bytes(),self.raw)

if __name__=="__main__":unittest.main()
