# SPDX-License-Identifier: MIT
import fcntl
import importlib.util
import os
from pathlib import Path
import socket
import struct
import unittest

spec=importlib.util.spec_from_file_location("headless_transport",Path(__file__).with_name("transport-contract.py"))
M=importlib.util.module_from_spec(spec);spec.loader.exec_module(M)


class Contract(unittest.TestCase):
    def setUp(self):
        self.g=M.Geometry(16,12);self.gen=os.urandom(16);self.fd=M.make_parent_buffer(self.g)
        self.cred=(os.getpid(),os.getuid(),os.getgid())
        self.s=M.Session(self.g,self.gen,self.cred,self.fd)

    def tearDown(self):
        os.close(self.fd)

    def test_capture_authority_exact_client_output_and_revoke(self):
        bridge,qt,out=object(),object(),object()
        a=M.CaptureAuthority(bridge,out)
        self.assertTrue(a.allowed(bridge,out))
        self.assertFalse(a.allowed(qt,out))
        self.assertFalse(a.allowed(bridge,object()))
        a.revoke();self.assertFalse(a.allowed(bridge,out))

    def test_real_memfd_seals_prevent_resize(self):
        with self.assertRaises(OSError):os.ftruncate(self.fd,self.g.bytes+4)
        with self.assertRaises(OSError):os.ftruncate(self.fd,0)
        self.assertEqual(fcntl.fcntl(self.fd,fcntl.F_GET_SEALS)&M.SEALS,M.SEALS)

    def test_one_capture_and_exact_parent_copy_ack(self):
        seq=self.s.capture()
        with self.assertRaises(ValueError):self.s.capture()
        pixels=bytes([0x79,0x56,0x34,0xff])*(self.g.width*self.g.height)
        self.assertEqual(os.pwrite(self.fd,pixels,0),len(pixels))
        self.assertEqual(self.s.ready(M.frame_packet(self.gen,seq,self.g),self.cred),pixels)
        with self.assertRaises(ValueError):self.s.capture()
        self.s.displayed(seq)
        self.assertEqual(self.s.capture(),seq+1)

    def test_reject_wrong_generation_geometry_sequence_credential(self):
        for data,cred in ((M.frame_packet(bytes(16),1,self.g),self.cred),
                          (M.frame_packet(self.gen,1,M.Geometry(12,16)),self.cred),
                          (M.frame_packet(self.gen,2,self.g),self.cred),
                          (M.frame_packet(self.gen,1,self.g),(self.cred[0]+1,*self.cred[1:]))):
            s=M.Session(self.g,self.gen,self.cred,self.fd);s.capture()
            with self.assertRaises(ValueError):s.ready(data,cred)
            self.assertEqual(s.state,"failed")
            with self.assertRaises(ValueError):s.capture()

    def test_actual_seqpacket_credentials_reject_unsolicited_fd_and_truncated(self):
        a,b=socket.socketpair(socket.AF_UNIX,socket.SOCK_SEQPACKET)
        try:
            a.setsockopt(socket.SOL_SOCKET,socket.SO_PASSCRED,1)
            raw=M.frame_packet(self.gen,1,self.g)
            b.sendmsg([raw],[(socket.SOL_SOCKET,socket.SCM_RIGHTS,struct.pack("i",self.fd))])
            with self.assertRaises(ValueError):M.checked_recv(a)
            b.send(raw+b"x")
            with self.assertRaises(ValueError):M.checked_recv(a)
            b.send(raw);self.assertEqual(M.checked_recv(a),(raw,self.cred))
        finally:a.close();b.close()

    def test_actual_forked_peer_frame_and_stop(self):
        a,b=socket.socketpair(socket.AF_UNIX,socket.SOCK_SEQPACKET)
        a.setsockopt(socket.SOL_SOCKET,socket.SO_PASSCRED,1);a.settimeout(3)
        pid=os.fork()
        if pid==0:
            try:
                a.close();b.settimeout(3)
                b.send(M.ready_packet(self.gen,self.g))
                if b.recv(1)!=b"C":os._exit(1)
                os.pwrite(self.fd,b"\x39"*self.g.bytes,0)
                b.send(M.frame_packet(self.gen,1,self.g))
                if b.recv(1)!=b"S":os._exit(2)
                b.send(M.stop_packet(self.gen,2))
                os._exit(0)
            except BaseException:os._exit(3)
        b.close()
        try:
            s=M.Session(self.g,self.gen,(pid,os.getuid(),os.getgid()),self.fd,require_ready=True)
            with self.assertRaises(ValueError):s.capture()
            raw,cred=M.checked_recv(a)
            self.assertEqual(cred[0],pid)
            self.assertIsNone(s.ready(raw,cred));self.assertEqual(s.state,"idle")
            self.assertEqual(s.capture(),1);a.send(b"C")
            raw,cred=M.checked_recv(a)
            self.assertEqual(cred[0],pid)
            self.assertEqual(s.ready(raw,cred),b"\x39"*self.g.bytes)
            s.displayed(1);self.assertEqual(s.stop(),2);a.send(b"S")
            raw,cred=M.checked_recv(a);self.assertIsNone(s.ready(raw,cred));self.assertEqual(s.state,"stopped")
        finally:
            a.close()
            _,status=os.waitpid(pid,0)
        self.assertEqual(os.waitstatus_to_exitcode(status),0)
        s.peer_exit();self.assertEqual(s.state,"closed")

    def test_only_ready_handshake_starts_session(self):
        s=M.Session(self.g,self.gen,self.cred,self.fd,require_ready=True)
        with self.assertRaises(ValueError):s.ready(M.frame_packet(self.gen,1,self.g),self.cred)
        self.assertEqual(s.state,"failed")

    def test_stop_does_not_accept_stale_frame(self):
        self.s.capture();seq=self.s.stop()
        with self.assertRaises(ValueError):self.s.ready(M.frame_packet(self.gen,seq,self.g),self.cred)
        self.assertEqual(self.s.state,"failed")

    def test_selected_input_no_system_hotkeys_or_duplicate(self):
        i=M.Input(self.g);i.key(1,"confirm",True)
        with self.assertRaises(ValueError):i.key(2,"confirm",True)
        with self.assertRaises(ValueError):i.key(2,"power",True)
        with self.assertRaises(ValueError):i.point(2,self.g.width,0)
        i.key(2,"confirm",False);i.key(3,"up",True)
        self.assertEqual(i.release_all(),("up",))
        i.point(4,0,0)

    def test_excessive_geometry(self):
        with self.assertRaises(ValueError):M.Geometry(2048,2048)
        with self.assertRaises(ValueError):M.Geometry(0,1)


if __name__=="__main__":unittest.main()

