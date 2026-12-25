#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Offline disposable synthetic Ed25519/regular-file fixtures. No live media."""
import copy
import hashlib
import io
import os
from pathlib import Path
import re
import subprocess
import struct
import tarfile
import tempfile
import unittest
from importlib.machinery import SourceFileLoader
from importlib.util import spec_from_loader,module_from_spec


ROOT=Path(__file__).resolve().parents[2]
LIB=ROOT/"system/rootfs/usr/libexec/banana"
s=spec_from_loader("private_ota_policy",SourceFileLoader("private_ota_policy",str(LIB/"duolite-private-ota-policy")))
p=module_from_spec(s);s.loader.exec_module(p)


def dtb(compatible=p.COMPATIBLE):
    def pad(data):return data+bytes((-len(data))%4)
    tree=struct.pack(">I",1)+b"\0\0\0\0"+struct.pack(">III",3,len(compatible),0)+pad(compatible)+struct.pack(">II",2,9)
    strings=b"compatible\0"; start=56; off=start+len(tree)
    return struct.pack(">10I",0xd00dfeed,off+len(strings),start,off,40,17,16,0,len(strings),len(tree))+bytes(16)+tree+strings


class Test(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory();self.d=Path(self.temp.name).resolve()
        self.private=self.d/"ephemeral-fixture-private.pem";self.pub=self.d/"ephemeral-fixture-public.pem"
        subprocess.run([p.OPENSSL,"genpkey","-algorithm","ED25519","-out",self.private],check=True,capture_output=True)
        subprocess.run([p.OPENSSL,"pkey","-in",self.private,"-pubout","-out",self.pub],check=True,capture_output=True)
        self.key=self.pub.read_bytes();self.work=self.d/"fp";self.work.mkdir()
        fp=p.key_fingerprint(self.key,self.work)
        self.identity={"schema":p.IDENTITY_SCHEMA,"mode":p.MODE,"board":p.BOARD,"family":p.FAMILY,"layout":p.LAYOUT,
          "owner_id":"a"*32,"release":"0.8.0.41-beta3","key_sha256":fp,"source_receipt_sha256":"1"*64,"owner_firmware_receipt_sha256":"2"*64}
        self.source=p.canonical(self.identity)
        self.target={**self.identity,"release":"0.8.0.41-beta4","source_receipt_sha256":"3"*64}
        self.manifest_path=self.d/"manifest";self.signature_path=self.d/"sig"
    def tearDown(self):self.temp.cleanup()
    def bundle(self,dt=dtb(),target=None):
        if target is None: target=self.target
        name="banana-duolite-rgds-"+target["release"]+".update.tar";self.archive=self.d/name
        files={"board":p.ota.FAMILY,"family":p.ota.FAMILY,"VERSION":(target["release"]+"\n").encode(),
               "Image":bytes(56)+b"ARM\x64"+bytes(4),p.ota.DTB:dt,"rootfs.squashfs":b"hsqsfixture not a filesystem"}
        hashes={k:{"bytes":len(body),"sha256":p.sha(body)} for k,body in files.items()}
        files["sha256sums"]="".join(hashes[k]["sha256"]+"  "+k+"\n" for k in sorted(hashes)).encode()
        with tarfile.open(self.archive,"w",format=tarfile.USTAR_FORMAT) as t:
            for k,v in sorted(files.items()):
                i=tarfile.TarInfo(name[:-4]+"/"+k);i.size=len(v);t.addfile(i,io.BytesIO(v))
        m={"schema":p.UPDATE_SCHEMA,"mode":p.MODE,"from_identity_sha256":p.sha(self.source),"target_identity":target,
           "archive":{"name":name,"bytes":self.archive.stat().st_size,"sha256":p.sha(self.archive.read_bytes())},"members":hashes}
        return m
    def sign(self,m):
        data=p.canonical(m);self.manifest_path.write_bytes(data)
        subprocess.run([p.OPENSSL,"pkeyutl","-sign","-inkey",self.private,"-rawin","-in",self.manifest_path,"-out",self.signature_path],check=True,capture_output=True)
        return data,self.signature_path.read_bytes()
    def check(self,m,dest=None):
        md,sig=self.sign(m)
        return p.verify(self.source,self.key,md,sig,self.archive,dest,work_parent=self.d)
    def test_signed_archive_extract_and_pinned_receipt(self):
        m=self.bundle();dest=self.d/"staged"
        self.check(m,dest)
        self.assertEqual((dest/"rootfs.squashfs").read_bytes(),b"hsqsfixture not a filesystem")
        receipt=self.d/"trusted";receipt.mkdir()
        card={"DISKSEQ":"7","SLOT":"a","INACTIVE_DEV":"179:3"}
        data,sig=self.sign(m);p.record(receipt,m,data,card);p.recheck(receipt,card)
        (dest/"sha256sums").write_text("forged on fixture writable data")
        self.assertIn(m["members"]["rootfs.squashfs"]["sha256"],(receipt/"sha256sums").read_text())
        with self.assertRaises(ValueError):p.recheck(receipt,{**card,"DISKSEQ":"8"})
        with (dest/"rootfs.squashfs").open("rb") as f:
            with self.assertRaises(ValueError):p.recheck(receipt,card,f.fileno())
    def test_wrong_owner_target_key_family_version(self):
        for field,value in (("owner_id","b"*32),("key_sha256","0"*64),("family","retroid-duo-rgds-v1"),("release","0.8.0.41-beta3")):
            self.bundle();m=self.bundle(target={**self.target,field:value})
            with self.subTest(field=field),self.assertRaises(ValueError):self.check(m)
    def test_wrong_starting_identity_and_bad_signature(self):
        m=self.bundle();md,sig=self.sign(m)
        other=p.canonical({**self.identity,"source_receipt_sha256":"4"*64})
        with self.assertRaises(ValueError):p.verify(other,self.key,md,sig,self.archive)
        with self.assertRaises(ValueError):p.verify(self.source,self.key,md,bytes(64),self.archive)
        with self.assertRaises(ValueError):p.verify(self.source,self.key,md.replace(b'private-owner-only-test',b'private-owner-only-xxxx'),sig,self.archive)
    def test_signed_wrong_dtb_refused_even_with_valid_signature(self):
        m=self.bundle(dt=dtb(b"retroidpocket,duo\0qcom,eliza\0"));dest=self.d/"bad"
        with self.assertRaises(ValueError):self.check(m,dest)
        self.assertFalse(dest.exists())
    def test_altered_outer_archive_refused(self):
        m=self.bundle();md,sig=self.sign(m);b=bytearray(self.archive.read_bytes());b[100]^=1;self.archive.write_bytes(b)
        with self.assertRaises(ValueError):p.verify(self.source,self.key,md,sig,self.archive)
    def test_noncanonical_duplicate_metadata_and_oversize(self):
        with self.assertRaises(ValueError):p.parse(b'{"a":1,"a":2}\n')
        with self.assertRaises(ValueError):p.parse(b'{ "a": 1 }\n')
        m=self.bundle();m["members"]["rootfs.squashfs"]["bytes"]=p.ota.MAX_ROOT+1
        with self.assertRaises(ValueError):self.check(m)
    def test_signed_expected_member_hash_not_untrusted_inner_list(self):
        m=self.bundle();m["members"]["Image"]["sha256"]="0"*64
        with self.assertRaises(ValueError):self.check(m)
    def test_signed_manifest_cannot_change_after_first_admission(self):
        m=self.bundle();md,sig=self.sign(m);r=self.d/"trusted";r.mkdir();card={"DISKSEQ":"7","SLOT":"a","INACTIVE_DEV":"179:3"}
        p.record(r,m,md,card);m["target_identity"]={**m["target_identity"],"source_receipt_sha256":"4"*64}
        with self.assertRaises(ValueError):p.record(r,m,p.canonical(m),card)
    def test_settings_list_only_signed_matching_local_candidates(self):
        def local(target,wrong_sig=False):
            m=self.bundle(target=target);data,sig=self.sign(m);archive=self.archive
            Path(str(archive)+".owner-manifest.json").write_bytes(data)
            Path(str(archive)+".owner-manifest.sig").write_bytes(bytes(64) if wrong_sig else sig)
            return archive
        good=local(self.target)
        newer=local({**self.target,"release":"0.8.0.41-beta5"})
        local({**self.target,"release":"0.8.0.41-beta6","owner_id":"b"*32})
        local({**self.target,"release":"0.8.0.41-beta7"},True)
        wrongsize=local({**self.target,"release":"0.8.0.41-beta8"})
        with wrongsize.open("ab") as f:f.write(b"x")
        symlink=local({**self.target,"release":"0.8.0.41-beta9"})
        old=symlink.with_suffix(".ordinary")
        symlink.rename(old);symlink.symlink_to(old)
        local({**self.target,"release":self.identity["release"]})
        self.assertEqual(p.settings_candidates(self.source,self.key,self.d,self.work),
                         [(newer,"0.8.0.41-beta5"),(good,"0.8.0.41-beta4")])
        # The display scan is intentionally not permission to install: a
        # same-size altered archive must still fail actual full verification.
        raw=bytearray(good.read_bytes());raw[100]^=1;good.write_bytes(raw)
        self.assertIn((good,"0.8.0.41-beta4"),p.settings_candidates(self.source,self.key,self.d,self.work))
        with self.assertRaises(ValueError):
            p.verify(self.source,self.key,Path(str(good)+".owner-manifest.json").read_bytes(),
                     Path(str(good)+".owner-manifest.sig").read_bytes(),good)
    def test_settings_list_wrong_key_and_bound(self):
        with self.assertRaises((ValueError,subprocess.CalledProcessError)):p.settings_candidates(self.source,b"not a public key",self.d,self.work)
        for i in range(256):(self.d/f"irrelevant-{i}").touch()
        with self.assertRaises(ValueError):p.settings_candidates(self.source,self.key,self.d,self.work)
    def test_regular_file_fd_does_not_follow_replaced_path(self):
        old=self.d/"fake-slot";old.write_bytes(b"original")
        command='exec 9<> "$1"; mv "$1" "$1.old"; printf replacement > "$1"; printf stage | dd of=/proc/self/fd/9 bs=5 count=1 conv=notrunc 2>/dev/null'
        subprocess.run(["sh","-c",command,"fixture",str(old)],check=True)
        self.assertEqual(old.read_bytes(),b"replacement")
        self.assertEqual((self.d/"fake-slot.old").read_bytes(),b"stagenal")
    def test_old_owner_marker_alone_never_enters_private_update(self):
        etc=self.d/"etc";etc.mkdir();(etc/"owner-local-test-only").write_bytes(p.OWNER_MARKER)
        stub=self.d/"forbidden";stub.write_text("echo BOOT_HELPER_CALLED; exit 88\n")
        script=self.d/"script";script.write_text((LIB/"update-duolite-rgds").read_text().replace("/etc/banana/",str(etc)+"/").replace("/usr/libexec/banana/update-duolite-boot",str(stub)))
        for cmd in ("apply","apply-private-local-signed","check","download","switch"):
            r=subprocess.run(["sh",str(script),cmd,"foo"],capture_output=True,text=True)
            self.assertNotEqual(r.returncode,0);self.assertNotIn("BOOT_HELPER_CALLED",r.stdout)
    def test_same_card_geometry_and_exact_live_mount_witness(self):
        sysblock=self.d/"class";sysdev=self.d/"dev";sysblock.mkdir();sysdev.mkdir()
        disk=self.d/"mmcblk0";disk.mkdir();(sysblock/"mmcblk0").symlink_to(disk)
        (disk/"device").mkdir();(disk/"device/type").write_text("SD\n");(disk/"removable").write_text("1\n");(disk/"diskseq").write_text("32\n")
        for n,start,size,label in ((1,32768,524288,"boot"),(2,557056,2097152,"banana-root-a"),(3,2654208,2097152,"banana-root-b"),(4,4751360,300000,"banana-data")):
            part=disk/f"mmcblk0p{n}";part.mkdir();(sysblock/part.name).symlink_to(part);(sysdev/f"179:{n}").symlink_to(part)
            for k,v in (("start",start),("size",size),("partition",n),("uevent","PARTNAME="+label),("dev",f"179:{n}")):(part/k).write_text(str(v)+"\n")
        mounts={"/":("179:2",{"ro"},"squashfs"),"/boot":("179:1",{"ro"},"vfat"),"/data":("179:4",{"rw"},"exfat")}
        def witness():return p.card_witness(True,sysblock=sysblock,sysdev=sysdev,read_mount=mounts.__getitem__)
        self.assertEqual(witness(),{"DISKSEQ":"32","SLOT":"a","INACTIVE_DEV":"179:3"})
        mounts["/"]=("179:3",{"ro"},"squashfs")
        self.assertEqual(witness()["INACTIVE_DEV"],"179:2")
        for path,new in (("/data",("8:4",{"rw"},"exfat")),("/",("8:2",{"ro"},"squashfs")),("/boot",("179:1",{"rw"},"vfat"))):
            before=mounts[path];mounts[path]=new
            with self.assertRaises(ValueError):witness()
            mounts[path]=before
        for path,value in ((disk/"device/type","MMC\n"),(disk/"diskseq","0\n"),(disk/"mmcblk0p4/start","99\n"),(disk/"mmcblk0p3/size","2\n"),(disk/"mmcblk0p4/uevent","PARTNAME=banana-new\n")):
            before=path.read_text();path.write_text(value)
            with self.assertRaises(ValueError):witness()
            path.write_text(before)

    def shell_fixture(self, bad_signature=False):
        """Entire private shell install path against ordinary file slots only.

        Replace *all* live SD/mount/cache operations before running any shell;
        the separate card-witness/FD unit tests cover actual guard predicates.
        Signature/archive/extraction, signed hashes, and real BLS helpers are
        used unmodified except paths and the explicitly synthetic raw FD check.
        """
        m=self.bundle();md,sig=self.sign(m)
        base=self.d/"fixture";base.mkdir()
        etc=base/"etc";etc.mkdir();run=base/"run";run.mkdir();data=base/"data";data.mkdir();updates=data/"updates";updates.mkdir()
        sys=base/"sys";sys.mkdir();disk=base/"disk";active=Path(str(disk)+"p2");inactive=Path(str(disk)+"p3")
        active.write_bytes(b"old root A");inactive.write_bytes(b"previous root B")
        (run/"disk").write_text(str(disk)+"\n");(run/"slot").write_text("a\n")
        (sys/"mmcblk0").mkdir();(sys/"mmcblk0/removable").write_text("1\n");(sys/"diskp3").mkdir();(sys/"diskp3/size").write_text("2097152\n")
        for n,b in (("board",b"duolite\n"),("release",(self.identity["release"]+"\n").encode()),("update-family",p.ota.FAMILY),
                    ("owner-local-test-only",p.OWNER_MARKER),("private-ota-enabled",p.MARKER)):(etc/n).write_bytes(b)
        owner=base/"identity";owner.write_bytes(self.source);pub=base/"public";pub.write_bytes(self.key)
        target=updates/self.archive.name;target.write_bytes(self.archive.read_bytes())
        Path(str(target)+".owner-manifest.json").write_bytes(md)
        Path(str(target)+".owner-manifest.sig").write_bytes(bytes(64) if bad_signature else sig)
        (data/"userdata").write_bytes(b"save data sentinel")
        boot=base/"boot";boot.mkdir();(boot/"Image").write_bytes(b"old working kernel")
        dt=boot/"dtbs/qcom"/p.ota.DTB;dt.parent.mkdir(parents=True);dt.write_bytes(b"old working dtb")
        entry=boot/"loader/entries/banana.conf";entry.parent.mkdir(parents=True)
        entry.write_text(f"title previous\nlinux /Image\ndevicetree /dtbs/qcom/{p.ota.DTB}\noptions root=PARTLABEL=banana-root-a rootwait ro\n")
        helper=base/"fixture-boot-helper";helper.write_text((LIB/"update-duolite-boot").read_text().replace("/boot",str(boot))+"\nduolite_guard(){ DUOLITE_CARD_VALIDATED=1; }\n")
        policy=base/"fixture-policy"
        policy.write_text(f'''#!/usr/bin/python3
import argparse,os,runpy,pathlib,sys
p=runpy.run_path({str(LIB/'duolite-private-ota-policy')!r}); P=pathlib.Path
parser=argparse.ArgumentParser(); parser.add_argument('--runtime',action='store_true');parser.add_argument('--recheck',action='store_true');parser.add_argument('--fd',type=int);parser.add_argument('--archive',type=P);parser.add_argument('--receipt',type=P);parser.add_argument('--extract',type=P)
a=parser.parse_args(); card={{'DISKSEQ':'123','SLOT':'a','INACTIVE_DEV':'179:3'}}
try:
 if a.recheck:
  p['recheck'](a.receipt,card)
  if a.fd is not None: assert os.fstat(a.fd).st_ino==P({str(inactive)!r}).stat().st_ino
 else:
  md=P(str(a.archive)+'.owner-manifest.json').read_bytes();sig=P(str(a.archive)+'.owner-manifest.sig').read_bytes()
  m=p['verify'](P({str(owner)!r}).read_bytes(),P({str(pub)!r}).read_bytes(),md,sig,a.archive,a.extract,a.receipt)
  p['record'](a.receipt,m,md,card)
except Exception as e: print(e,file=sys.stderr);sys.exit(1)
''');policy.chmod(0o755)
        shell=(LIB/"update-duolite-rgds").read_text()
        for old,new in (("/etc/banana/",str(etc)+"/"),("/run/banana-private-ota.XXXXXX",str(base/"receipt.XXXXXX")),("/run/banana",str(run)),
                        ("/data/banana",str(data)),("/usr/libexec/banana/update-duolite-boot",str(helper)),("/usr/libexec/banana/duolite-private-ota-policy",str(policy)),
                        ("/dev/mmcblk0",str(disk)),("/sys/class/block/",str(sys)+"/"),("/boot",str(boot)),('[ -b "$PART" ]','[ -f "$PART" ]')):
            shell=shell.replace(old,new)
        # No mount, global sync/drop-cache, network or hardware call may run.
        for function in ("uncache","boot_rw","boot_ro"):
            shell=re.sub(r"(?m)^"+function+r"\(\) \{[^\n]*\}$",function+"() { :; }",shell)
        shell=re.sub(r"(?m)^\s+mount -o remount,ro .*?$","        : # fixture no mount",shell)
        shell=shell.replace("#!/bin/sh\n","#!/bin/sh\nsync(){ :; }\n",1)
        script=base/"fixture-update";script.write_text(shell)
        result=subprocess.run(["sh",str(script),"apply-private-local-signed",str(target)],env=dict(os.environ,BANANA_RUN=str(run),BANANA_DATA=str(data)),capture_output=True,text=True)
        self.assertEqual(active.read_bytes(),b"old root A")
        self.assertEqual((data/"userdata").read_bytes(),b"save data sentinel")
        if bad_signature:
            self.assertNotEqual(result.returncode,0,result.stdout+result.stderr)
            self.assertEqual(inactive.read_bytes(),b"previous root B")
            self.assertIn("banana-root-a",entry.read_text());self.assertFalse((entry.parent/"banana-recovery.conf").exists())
        else:
            self.assertEqual(result.returncode,0,result.stdout+result.stderr)
            self.assertEqual(inactive.read_bytes(),b"hsqsfixture not a filesystem")
            self.assertIn("banana-root-b",entry.read_text())
            self.assertIn("banana-root-a",(entry.parent/"banana-recovery.conf").read_text())
            self.assertEqual((boot/"a/Image").read_bytes(),b"old working kernel")
    def test_signed_full_private_shell_ordinary_slots(self): self.shell_fixture()
    def test_invalid_signature_before_ordinary_slot_or_recovery_write(self): self.shell_fixture(True)


if __name__=="__main__":unittest.main(verbosity=2)
