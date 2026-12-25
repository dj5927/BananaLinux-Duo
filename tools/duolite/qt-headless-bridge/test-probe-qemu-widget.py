# SPDX-License-Identifier: MIT
import array
import os
from pathlib import Path
import runpy
import socket
import tempfile
import unittest

P=runpy.run_path(str(Path(__file__).with_name("probe-qemu-widget.py")))


class TestProbe(unittest.TestCase):
    def test_actual_credential_packet(self):
        a,b=socket.socketpair(socket.AF_UNIX,socket.SOCK_SEQPACKET)
        try:
            a.setsockopt(socket.SOL_SOCKET,socket.SO_PASSCRED,1)
            gen=b"0123456789abcdef"
            for kind,seq in [(3,0),(1,1),(2,2)]:
                geom=(10,10,40,P["FORMAT"],400 if kind==1 else 0) if kind!=2 else (0,0,0,0,0)
                b.send(P["FRAME"].pack(b"BQF1",1,kind,0,gen,seq,*geom))
                P["frame"](a,gen,os.getpid(),kind,seq,10,10)
            # A real foreign FD is closed, not admitted as frame data.
            raw=P["FRAME"].pack(b"BQF1",1,1,0,gen,3,10,10,40,P["FORMAT"],400)
            fd=os.open("/dev/null",os.O_RDONLY)
            try:
                before=len(os.listdir("/proc/self/fd"))
                b.sendmsg([raw],[(socket.SOL_SOCKET,socket.SCM_RIGHTS,array.array("i",[fd]))])
                with self.assertRaises(RuntimeError):
                    P["frame"](a,gen,os.getpid(),1,3,10,10)
                self.assertEqual(before,len(os.listdir("/proc/self/fd")))
            finally:
                os.close(fd)
            b.send(raw)
            with self.assertRaises(RuntimeError):
                P["frame"](a,gen,os.getpid()+1,1,3,10,10)
        finally:
            a.close();b.close()

    def test_control_exact(self):
        a,b=socket.socketpair(socket.AF_UNIX,socket.SOCK_SEQPACKET)
        try:
            gen=b"0123456789abcdef"
            P["ctl"](a,gen,1,1,5,1)
            self.assertEqual(P["CTL"].unpack(b.recv(40)),(b"BQC1",1,1,0,gen,1,5,1))
        finally:
            a.close();b.close()

    def test_color_samples(self):
        w=h=24
        d=bytearray(w*h*4)
        samples=[(w//8,h//6,(24,56,96)),(w//8,h//2,(216,40,60)),
                 (w//8,5*h//6,(35,170,90)),(w//2,h//2,(245,220,65))]
        for x,y,(r,g,b) in samples:
            d[(y*w+x)*4:(y*w+x)*4+4]=bytes((b,g,r,0xFF))
        self.assertEqual(P["sample"](d,w,h),[v for _,_,v in samples])

    def test_actual_trace_contract(self):
        q=P["QPA"][0]
        P["trace_check"]('qt.core.library: "/'+q+'" loaded library',[q])
        for path in ("/dev/dri/card0","/dev/input/event4","/dev/uinput","/run/seatd.sock","/sys/class/drm"):
            with self.subTest(path=path),self.assertRaises(RuntimeError):
                P["trace_check"]('123 openat(AT_FDCWD,"'+path+'",O_RDONLY)= -1',[])
        with self.assertRaises(RuntimeError):
            P["trace_check"]("Qt app says exposed",[q])

    def test_no_special_scratch_nodes(self):
        with tempfile.TemporaryDirectory() as name:
            root=Path(name)
            (root/"regular").write_text("a")
            (root/"absolute-target-alias").symlink_to("/etc/passwd")
            P["safe_tree"](root)
            os.mkfifo(root/"fifo")
            with self.assertRaises(RuntimeError):
                P["safe_tree"](root)


if __name__=="__main__":
    unittest.main()
