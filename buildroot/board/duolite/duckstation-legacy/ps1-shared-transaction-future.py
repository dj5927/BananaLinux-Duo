"""Future POSIX shared card transaction; NOT hooked into any engine.
All PS1 engines must use the same advisory lock before taking the snapshot.
The owner must witness orderly emulator exit and a real save acknowledgement.
"""
import contextlib, fcntl, hashlib, os, secrets, stat, tempfile, unittest
from pathlib import Path
SIZE=131072
LOCK=".banana-psx-save.lock"
def valid(data):return len(data)==SIZE and data[:2]==b"MC"
def digest(data):return hashlib.sha256(data).hexdigest()
def identity(s):return (s.st_dev,s.st_ino,s.st_size,s.st_mtime_ns,s.st_ctime_ns)
def read_regular_at(fd,name,absent_ok=False):
    try:f=os.open(name,os.O_RDONLY|os.O_NOFOLLOW|os.O_CLOEXEC,dir_fd=fd)
    except FileNotFoundError:
        if absent_ok:return None
        raise
    try:
        a=os.fstat(f)
        if not stat.S_ISREG(a.st_mode) or a.st_nlink!=1 or a.st_size!=SIZE:raise ValueError("non-regular or non-raw card")
        b=b""
        while len(b)<SIZE:
            block=os.read(f,SIZE-len(b))
            if not block:break
            b+=block
        z=os.fstat(f)
        if identity(a)!=identity(z) or not valid(b):raise ValueError("invalid or changed card")
        return (identity(z),digest(b),b,stat.S_IMODE(z.st_mode))
    finally:os.close(f)
class SharedPSXCard:
    def __init__(self, directory, basename):
        if not basename.endswith(".srm") or not basename[:-4] or "/" in basename or "\\" in basename or "\x00" in basename:raise ValueError("unsafe canonical name")
        self.directory=Path(directory);self.name=basename;self.fd=None;self.lock=None
    def __enter__(self):
        self.fd=os.open(self.directory,os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW|os.O_CLOEXEC)
        try:
            self.lock=os.open(LOCK,os.O_CREAT|os.O_RDWR|os.O_NOFOLLOW|os.O_CLOEXEC,0o600,dir_fd=self.fd)
            st=os.fstat(self.lock)
            if not stat.S_ISREG(st.st_mode) or st.st_nlink!=1:raise ValueError("unsafe shared lock")
            fcntl.flock(self.lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
            self.original=read_regular_at(self.fd,self.name,True)
            self.committed=False
            return self
        except BaseException:
            self.__exit__(None,None,None);raise
    def __exit__(self,*args):
        if self.lock is not None:os.close(self.lock);self.lock=None
        if self.fd is not None:os.close(self.fd);self.fd=None
    def stage(self,working):
        if self.lock is None:raise RuntimeError("transaction lock not held")
        if self.original is None:return
        f=os.open(working,os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW|os.O_CLOEXEC,0o600)
        with os.fdopen(f,"wb") as stream:stream.write(self.original[2]);stream.flush();os.fsync(stream.fileno())
    def commit(self,working,*,owner_orderly_exit,owner_saved_confirmed):
        if self.lock is None or self.committed:raise RuntimeError("closed or committed")
        if owner_orderly_exit is not True or owner_saved_confirmed is not True:raise ValueError("no witnessed orderly save")
        working=Path(working);wf=os.open(working.parent,os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW|os.O_CLOEXEC)
        try:returned=read_regular_at(wf,working.name)
        finally:os.close(wf)
        def check():
            now=read_regular_at(self.fd,self.name,True)
            if (None if now is None else now[:2])!=(None if self.original is None else self.original[:2]):
                raise ValueError("canonical changed; preserve both")
        check()
        if self.original and returned[1]==self.original[1]:return "unchanged"
        tmp=".banana-card-"+secrets.token_hex(16)+".tmp"
        renamed=False
        try:
            f=os.open(tmp,os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW|os.O_CLOEXEC,0o600,dir_fd=self.fd)
            with os.fdopen(f,"wb") as stream:
                if self.original:os.fchmod(stream.fileno(),self.original[3])
                stream.write(returned[2]);stream.flush();os.fsync(stream.fileno())
            check()
            # All cooperating engines hold the same lock. Noncooperating
            # external writers cannot be made atomic with advisory flock;
            # that is why none of the actual engines may be activated yet.
            os.replace(tmp,self.name,src_dir_fd=self.fd,dst_dir_fd=self.fd);renamed=True;self.committed=True
            try:os.fsync(self.fd)
            except OSError as exc:raise RuntimeError("replace happened; directory durability uncertain; preserve evidence") from exc
            if read_regular_at(self.fd,self.name)[1]!=returned[1]:raise RuntimeError("post-replace digest mismatch")
            return "committed"
        finally:
            if not renamed:
                with contextlib.suppress(FileNotFoundError):os.unlink(tmp,dir_fd=self.fd)
class Test(unittest.TestCase):
    def setUp(self):
        self.t=tempfile.TemporaryDirectory();self.p=Path(self.t.name);self.c=self.p/"test.srm";self.w=self.p/"working.mcd";self.raw=b"MC"+b"\0"*(SIZE-2);self.new=self.raw[:-1]+b"x";self.c.write_bytes(self.raw)
    def tearDown(self):self.t.cleanup()
    def run_commit(self,t):return t.commit(self.w,owner_orderly_exit=True,owner_saved_confirmed=True)
    def test_commit(self):
        with SharedPSXCard(self.p,self.c.name) as t:
            t.stage(self.w);self.assertEqual(self.w.read_bytes(),self.raw);self.w.write_bytes(self.new);self.assertEqual(self.run_commit(t),"committed")
        self.assertEqual(self.c.read_bytes(),self.new)
    def test_lock(self):
        with SharedPSXCard(self.p,self.c.name):
            with self.assertRaises(BlockingIOError):
                with SharedPSXCard(self.p,self.c.name):pass
    def test_nonorderly(self):
        with SharedPSXCard(self.p,self.c.name) as t:
            t.stage(self.w); self.w.write_bytes(self.new)
            with self.assertRaises(ValueError):t.commit(self.w,owner_orderly_exit=False,owner_saved_confirmed=True)
        self.assertEqual(self.c.read_bytes(),self.raw)
    def test_conflict(self):
        with SharedPSXCard(self.p,self.c.name) as t:
            t.stage(self.w);self.w.write_bytes(self.new);self.c.write_bytes(self.raw[:-1]+b"y")
            with self.assertRaises(ValueError):self.run_commit(t)
        self.assertEqual(self.c.read_bytes(),self.raw[:-1]+b"y")
    def test_invalid(self):
        with SharedPSXCard(self.p,self.c.name) as t:
            t.stage(self.w);self.w.write_bytes(b"MC")
            with self.assertRaises(ValueError):self.run_commit(t)
        self.assertEqual(self.c.read_bytes(),self.raw)
    def test_unchanged(self):
        ino=self.c.stat().st_ino
        with SharedPSXCard(self.p,self.c.name) as t:t.stage(self.w);self.assertEqual(self.run_commit(t),"unchanged")
        self.assertEqual(self.c.stat().st_ino,ino)
    def test_new(self):
        self.c.unlink()
        with SharedPSXCard(self.p,self.c.name) as t:t.stage(self.w);self.w.write_bytes(self.new);self.assertEqual(self.run_commit(t),"committed")
        self.assertEqual(self.c.read_bytes(),self.new)
    def test_symlink(self):
        self.c.unlink();self.c.symlink_to(self.w);self.w.write_bytes(self.raw)
        with self.assertRaises(OSError):
            with SharedPSXCard(self.p,self.c.name):pass
if __name__=="__main__":unittest.main()
