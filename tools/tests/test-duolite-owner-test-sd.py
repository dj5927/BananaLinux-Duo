#!/usr/bin/env python3
"""Actual sparse GPT/FAT16 + tiny synthetic private roots. Never actual owner firmware."""
import argparse,gzip,hashlib,importlib.util,json,os
from pathlib import Path
import shutil,struct,subprocess,tempfile,unittest,uuid,zlib
from unittest.mock import patch

ROOT=Path(__file__).resolve().parents[2]
def load(name,path):
    s=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
B=load("builder",ROOT/"tools/duolite/build-owner-test-sd.py")
R=B.R;V=B.V

def root_image(src,out):
    subprocess.run([str(ARGS.mksquashfs),str(src),str(out),"-comp","lz4","-all-root","-no-progress",
                    "-processors","1","-mem","64M","-mkfs-time","0","-all-time","0"],check=True,stdout=subprocess.DEVNULL)
def fake_gpt(raw,ids):
    mbr=bytearray(V.S);struct.pack_into("<B3sB3sII",mbr,446,0,b"\x00\x02\x00",0xee,b"\xff\xff\xff",1,V.SIZE//V.S-1)
    mbr[510:512]=b"\x55\xaa";table=bytearray(128*128)
    for i,(start,count,name,typ,flags) in enumerate(V.PARTS):
        struct.pack_into("<16s16sQQQ72s",table,i*128,uuid.UUID(typ).bytes_le,ids[i].bytes_le,start,start+count-1,flags,name.encode("utf-16le"))
    disk=uuid.uuid4().bytes_le
    with raw.open("xb+") as f:
        f.truncate(V.SIZE);f.write(mbr)
        for pos,other,at in ((1,V.SIZE//V.S-1,2),(V.SIZE//V.S-1,1,V.SIZE//V.S-33)):
            h=bytearray(V.S)
            struct.pack_into("<8sIIIIQQQQ16sQIII",h,0,b"EFI PART",65536,92,0,0,pos,other,34,V.SIZE//V.S-34,disk,at,128,128,zlib.crc32(table))
            struct.pack_into("<I",h,16,zlib.crc32(h[:92]))
            f.seek(pos*V.S);f.write(h);f.seek(at*V.S);f.write(table)
class OwnerSD(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory(prefix="synthetic-owner-sd-");self.addCleanup(self.tmp.cleanup)
        self.w=Path(self.tmp.name).resolve()
        # Only tiny fake firmware, never a source or actual firmware hash preimage.
        self.clean_src=self.w/"clean-src";self.owner_src=self.w/"owner-src"
        p=json.loads((ROOT/"tools/duolite/owner-alpha6-firmware-policy.json").read_text())
        firmware=[]
        for root,version in ((self.clean_src,R.VERSION),(self.owner_src,"0.8.0.41-duo-alpha.6")):
            etc=root/"etc/banana";etc.mkdir(parents=True)
            for k,v in (("board","duolite"),("update-family",R.FAMILY),("release",version)):(etc/k).write_text(v+"\n")
            module=root/"lib/modules"/B.KERNEL_RELEASE/"kernel/fixture.ko";module.parent.mkdir(parents=True);module.write_bytes(b"SYNTHETIC MODULE, NOT ELF")
            (module.parent.parent/"modules.dep").write_text("kernel/fixture.ko:\n")
            for item in p["firmware"]:(root/item["path"]).parent.mkdir(parents=True,exist_ok=True)
        for i,item in enumerate(p["firmware"]):
            dummy=("SYNTHETIC OWNER FIRMWARE NOT REAL %03d"%i).encode()
            (self.owner_src/item["path"]).write_bytes(dummy)
            firmware.append({"path":item["path"],"bytes":len(dummy),"sha256":B.data_sha(dummy),"uid":0,"gid":0,"mode":"644"})
        (self.clean_src/B.OLD).write_bytes(B.OLD_CONTENT)
        updater=self.clean_src/"usr/libexec/banana/update-duolite-rgds";updater.parent.mkdir(parents=True)
        updater.write_bytes(b"#!/bin/sh\n"+B.UPDATE_POLICY+b"\n  exit 1\ndone\n");updater.chmod(0o755)
        self.owner=self.w/"owner.sq";self.clean=self.w/"clean.sq"
        root_image(self.owner_src,self.owner);root_image(self.clean_src,self.clean)
        self.policy={"owner_bytes":self.owner.stat().st_size,"owner_sha256":R.digest(self.owner),"owner_version":"0.8.0.41-duo-alpha.6","firmware":firmware}
        self.manifest={"format":R.FORMAT,"family":R.FAMILY,"version":R.VERSION,
          "clean_sha256":R.digest(self.clean),"clean_bytes":self.clean.stat().st_size,
          "clean_pseudo_limit":16*1024**2,"root_limit":16*1024**2,
          "owner_sha256":R.digest(self.owner),"owner_bytes":self.owner.stat().st_size}
        self.manifest_sha=B.data_sha(json.dumps(self.manifest).encode())
        self.modules=B.module_inventory(self.clean,ARGS.unsquashfs,self.w,16*1024**2)
        self.receipt={"format":B.RECEIPT_FORMAT,"clean_sha256":self.manifest["clean_sha256"],"manifest_sha256":self.manifest_sha,
          "kernel_extra_firmware_empty":True,"no_firmware_files_or_aliases":True,"private_component_only":True,"excluded_firmware_paths":17,
          "ota_enabled":False,"physical_boot_verified":False,"public_distribution_approved":False,
          "source_commit":"a"*40,"source_tree":"b"*40,"buildroot_commit":B.PIN,
          "resolved_config_sha256":"c"*64,"resolved_kernel_config_sha256":"d"*64,"workflow_run_id":"123"}
        self.boot={"kernel_release":B.KERNEL_RELEASE,"boot_assets":{V.KERNEL:{"bytes":64,"sha256":B.data_sha(b"fake")},
                     V.DTB:{"bytes":64,"sha256":B.data_sha(b"dtb")}}}
        self.update_witness()
    def update_witness(self):
        self.receipt["boot_compatibility"]={"format":B.WITNESS_FORMAT,"clean_sha256":self.receipt["clean_sha256"],
          "kernel_release":B.KERNEL_RELEASE,"kernel_extra_firmware_empty":True,
          "resolved_kernel_config_sha256":self.receipt["resolved_kernel_config_sha256"],
          "boot_assets":{k:dict(v) for k,v in self.boot["boot_assets"].items() if k in (V.KERNEL,V.DTB)},"modules":self.modules}
    def test_missing_or_wrong_boot_proof_before_owner_input(self):
        witness=self.receipt.pop("boot_compatibility")
        with self.assertRaisesRegex(ValueError,"missing independent"):
            B.build(self.manifest,self.manifest_sha,self.receipt,"e"*64,self.w/"no-clean",self.w/"no-owner",self.w/"no-output",self.policy,self.boot,ARGS.unsquashfs,ARGS.mksquashfs)
        self.receipt["boot_compatibility"]=witness
        self.receipt["boot_compatibility"]["boot_assets"][V.KERNEL]["sha256"]="f"*64
        with self.assertRaisesRegex(ValueError,"kernel or DTB mismatch"):
            B.build(self.manifest,self.manifest_sha,self.receipt,"e"*64,self.w/"no-clean",self.w/"no-owner",self.w/"no-output",self.policy,self.boot,ARGS.unsquashfs,ARGS.mksquashfs)
        self.assertFalse((self.w/"no-output").exists())
    def test_module_byte_mismatch(self):
        (self.clean_src/"lib/modules"/B.KERNEL_RELEASE/"kernel/fixture.ko").write_bytes(b"different")
        changed=self.w/"different.sq";root_image(self.clean_src,changed)
        self.assertNotEqual(self.modules,B.module_inventory(changed,ARGS.unsquashfs,self.w,16*1024**2))
    def test_future_boot_witness_metadata_only(self):
        # Actual module extraction, tiny synthetic ARM64-header/DTB
        # placeholders, exact git fixture provenance; not real kernel code.
        source=self.w/"source";source.mkdir()
        subprocess.run(["git","-C",str(source),"init","-q"],check=True)
        (source/"fixture").write_text("synthetic source only")
        subprocess.run(["git","-C",str(source),"add","fixture"],check=True)
        subprocess.run(["git","-C",str(source),"-c","user.name=Fixture","-c","user.email=fixture@example.invalid","commit","-qm","fixture"],check=True)
        self.receipt.pop("boot_compatibility")
        self.receipt["source_commit"]=subprocess.check_output(["git","-C",str(source),"rev-parse","HEAD"],text=True).strip()
        self.receipt["source_tree"]=subprocess.check_output(["git","-C",str(source),"rev-parse","HEAD^{tree}"],text=True).strip()
        transfer=self.w/"transfer";transfer.mkdir()
        (transfer/"manifest.json").write_text(json.dumps(self.manifest))
        shutil.copyfile(self.clean,transfer/"owner-clean-rootfs.squashfs")
        build=self.w/"build";images=build/"images";images.mkdir(parents=True)
        shutil.copyfile(self.clean,images/"rootfs.squashfs")
        image=bytearray(128);image[56:60]=b"ARMd";(images/"Image").write_bytes(image)
        (images/"sm6125-retroid-pocket-duo-lite.dtb").write_bytes(b"\xd0\x0d\xfe\xedSYNTHETIC")
        kernel=build/"build/linux-custom";(kernel/"include/config").mkdir(parents=True)
        cfg=kernel/".config";cfg.write_text('CONFIG_EXTRA_FIRMWARE=""\n')
        (kernel/"include/config/kernel.release").write_text(B.KERNEL_RELEASE+"\n")
        self.receipt["resolved_kernel_config_sha256"]=R.digest(cfg)
        rp=transfer/"receipt.json";rp.write_text(json.dumps(self.receipt))
        rp_sha=R.digest(rp)
        out=self.w/"separate-witness.json"
        B.record_witness(build,transfer,rp,rp_sha,out,ARGS.unsquashfs,source)
        observed=json.loads(out.read_text())
        self.assertEqual(observed["boot_compatibility"]["boot_assets"][V.KERNEL],B.bytes_sha(images/"Image"))
        self.assertEqual(observed["boot_compatibility"]["modules"],self.modules)
        self.assertEqual(R.digest(rp),rp_sha)
        self.assertFalse(observed["public_distribution_approved"])
        self.assertEqual(sorted(p.name for p in transfer.iterdir()),["manifest.json","owner-clean-rootfs.squashfs","receipt.json"])
        with self.assertRaisesRegex(ValueError,"mismatch"):
            B.verify_compatibility(observed,self.boot) # new kernel hashes not old synthetic owner pin
    def make_donor(self):
        boot=self.w/"boot.vfat"
        with boot.open("xb") as f:f.truncate(V.PARTS[0][1]*V.S)
        subprocess.run([str(ARGS.mkfs),"-a","-F","16","-s","8","-R","8","-n","BANANA-BOOT",str(boot)],check=True,stdout=subprocess.DEVNULL)
        ids=[uuid.uuid4() for _ in range(3)]
        for d in ("dtbs","dtbs/qcom","loader","loader/entries"):V.run("mmd","-i",boot,"::/"+d)
        inputs={"Image":b"SYNTHETIC KERNEL ONLY",V.DTB:b"SYNTHETIC DTB ONLY",
                V.BLS:(V.HERE/"banana.conf").read_text().replace("@DUO_ROOT_A@",str(ids[1])).encode()}
        for i,(name,content) in enumerate(inputs.items()):
            f=self.w/("asset-"+str(i));f.write_bytes(content);V.run("mcopy","-i",boot,f,"::/"+name)
        self.boot["boot_assets"]={k:{"bytes":len(v),"sha256":B.data_sha(v)} for k,v in inputs.items()}
        raw=self.w/"donor.raw";fake_gpt(raw,ids)
        with raw.open("r+b") as f:
            B.sparse_copy(boot,f,V.PARTS[0][0]*V.S,0,V.PARTS[0][1]*V.S)
            for p in V.PARTS[1:]:B.sparse_copy(self.owner,f,p[0]*V.S,0,self.owner.stat().st_size)
        self.assertEqual(V.check_pairs(raw,self.owner)["sha256"],R.digest(self.owner))
        self.boot["raw_sha256"]=R.digest(raw)
        compressed=self.w/"owner.gz"
        with raw.open("rb") as f,compressed.open("wb") as g:
            with gzip.GzipFile(fileobj=g,mode="wb",filename="",mtime=0,compresslevel=1) as z:shutil.copyfileobj(f,z,V.CHUNK)
        self.boot.update(gzip_sha256=R.digest(compressed),gzip_bytes=compressed.stat().st_size)
        self.update_witness();return compressed,ids
    def test_actual_fresh_sparse_test_sd(self):
        owner,old_ids=self.make_donor();sha=R.digest(owner);out=self.w/"output"
        # Synthetic fixture uses tiny sparse roots; actual policy's large
        # free-space and RAM constraints remain in production.
        with patch.object(B.shutil,"disk_usage",return_value=shutil._ntuple_diskusage(16*1024**3,0,16*1024**3)):
            B.build(self.manifest,self.manifest_sha,self.receipt,"e"*64,self.clean,owner,out,self.policy,self.boot,ARGS.unsquashfs,ARGS.mksquashfs)
        self.assertEqual(R.digest(owner),sha)
        self.assertEqual({p.name for p in out.iterdir()},{"receipt.json","PRIVATE-OWNER-SD-TEST-ONLY.txt","banana-duolite-owner-local-test.img.gz"})
        proof=json.loads((out/"receipt.json").read_text())
        self.assertFalse(proof["ota_enabled"]);self.assertFalse(proof["physical_boot_verified"])
        self.assertNotIn(proof["ab"]["root_a"],[str(x) for x in old_ids])
        self.assertNotIn(proof["ab"]["root_b"],[str(x) for x in old_ids])
        self.assertEqual(proof["gzip"]["sha256"],R.digest(out/"banana-duolite-owner-local-test.img.gz"))
        compact=self.w/"test-root.sq"
        with gzip.open(out/"banana-duolite-owner-local-test.img.gz","rb") as f,compact.open("xb") as dst:
            f.seek(V.PARTS[1][0]*V.S);data=f.read(proof["ab"]["squashfs_bytes"]);dst.write(data)
        got=R.run([ARGS.unsquashfs,"-cat",compact,B.NEW]);self.assertEqual(got,B.NEW_CONTENT)
        with self.assertRaises(R.Reject):R.run([ARGS.unsquashfs,"-cat",compact,B.OLD])
        self.assertEqual(R.digest(self.clean),self.manifest["clean_sha256"])
        # The regular bootable test root still cannot become even a
        # private qualification OTA envelope.
        P=load("package",ROOT/"tools/duolite/package-ota.py")
        imgs=self.w/"packaging-inputs";imgs.mkdir()
        shutil.copyfile(compact,imgs/"rootfs.squashfs")
        (imgs/"Image").write_bytes(b"fake");(imgs/P.DTB).write_bytes(b"fake")
        packaged=self.w/"no-ota"
        with self.assertRaisesRegex(ValueError,"owner-local test root cannot"):
            P.package(imgs,packaged,ARGS.unsquashfs,True)
        self.assertFalse(packaged.exists())
        print("PASS actual synthetic owner-only GPT/FAT16, both equal new roots, new marker, old inputs unchanged")
if __name__=="__main__":
    a=argparse.ArgumentParser()
    for n in ("mksquashfs","unsquashfs","mkfs"):a.add_argument("--"+n,type=Path,required=True)
    ARGS=a.parse_args();unittest.main(argv=[__file__],verbosity=2)
