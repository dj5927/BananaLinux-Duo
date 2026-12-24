#!/usr/bin/env python3
"""Genuine FAT16/GPT/SquashFS tools, synthetic bytes only; no owner firmware."""
import argparse,hashlib,json,runpy,struct,subprocess,tempfile,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
M=runpy.run_path(str(ROOT/"tools/duolite/compose-current-owner-sd.py"))
R=M["R"];V=M["V"];B=M["B"];VERSION=M["VERSION"]
SYNTH=b"SYNTHETIC NOT VENDOR FIRMWARE\x00"*5
FP="lib/firmware/qcom/fixture.bin"
def squash(src,out):
    subprocess.run([str(A.mksquashfs),str(src),str(out),"-comp","lz4","-noappend","-exit-on-error",
                    "-all-root","-no-progress","-processors","1","-mem","64M","-mkfs-time","0","-all-time","0"],
                   check=True,stdout=subprocess.DEVNULL)
class Fresh(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory(prefix="current-lite-synthetic-");self.addCleanup(self.tmp.cleanup)
        self.w=Path(self.tmp.name).resolve()
    def make_assets(self):
        kernel=self.w/"Image";dtb=self.w/V.DTB.split("/")[-1]
        k=bytearray(64);k[56:60]=b"ARM\x64";kernel.write_bytes(k+b"SYNTHETIC IMAGE NOT BOOTABLE")
        d=bytearray(40);d[:8]=struct.pack(">II",0xd00dfeed,40);dtb.write_bytes(d)
        return kernel,dtb
    def test_exact_current_root_and_new_boot(self):
        clean_src=self.w/"clean-src";owner_src=self.w/"owner-src"
        for root,ver in ((clean_src,VERSION),(owner_src,"0.8.0.41-duo-alpha.6")):
            etc=root/"etc/banana";etc.mkdir(parents=True)
            for k,v in (("board","duolite"),("update-family",R.FAMILY),("release",ver)):(etc/k).write_text(v+"\n")
            (root/FP).parent.mkdir(parents=True)
        (owner_src/FP).write_bytes(SYNTH)
        (clean_src/B["OLD"]).write_bytes(B["OLD_CONTENT"])
        updater=clean_src/"usr/libexec/banana/update-duolite-rgds";updater.parent.mkdir(parents=True)
        updater.write_bytes(b"#!/bin/sh\n"+B["UPDATE_POLICY"]+b"\n  exit 1\ndone\n");updater.chmod(0o755)
        module=clean_src/"lib/modules"/B["KERNEL_RELEASE"]/"kernel/fixture.ko";module.parent.mkdir(parents=True)
        module.write_bytes(b"SYNTHETIC MODULE NOT ELF")
        (module.parent.parent/"modules.dep").write_text("kernel/fixture.ko:\n")
        clean=self.w/"clean.sq";owner=self.w/"owner.sq";squash(clean_src,clean);squash(owner_src,owner)
        manifest={"format":R.FORMAT,"family":R.FAMILY,"version":VERSION,"clean_sha256":R.digest(clean),
                  "clean_bytes":clean.stat().st_size,"clean_pseudo_limit":16*1024**2,"root_limit":16*1024**2,
                  "owner_sha256":R.digest(owner),"owner_bytes":owner.stat().st_size}
        policy={"owner_version":"0.8.0.41-duo-alpha.6","owner_sha256":R.digest(owner),"owner_bytes":owner.stat().st_size,
                "firmware":[{"path":FP,"bytes":len(SYNTH),"sha256":hashlib.sha256(SYNTH).hexdigest(),"uid":0,"gid":0,"mode":"644"}]}
        mp=self.w/"manifest.json";mp.write_text(json.dumps(manifest))
        self.assertEqual(R.load_manifest(mp,R.digest(mp),VERSION),manifest)
        with self.assertRaises(ValueError):R.load_manifest(mp,R.digest(mp)) # old beta1 gate unchanged
        modules=B["module_inventory"](clean,A.unsquashfs,self.w,16*1024**2)
        out=self.w/"reconstructed"
        r=R.reconstruct(manifest,clean,owner,out,A.unsquashfs,A.mksquashfs,policy,VERSION)
        self.assertEqual(r["version"],VERSION)
        marked=self.w/"current.sq";marker_work=self.w/"mark";marker_work.mkdir()
        B["switch_marker"](out/"rootfs.owner-local.squashfs",marked,marker_work,32*1024**2,16*1024**2,A.unsquashfs,A.mksquashfs,VERSION)
        self.assertEqual(B["module_inventory"](marked,A.unsquashfs,self.w,16*1024**2),modules)
        self.assertEqual(V.run(A.unsquashfs,"-cat",marked,B["NEW"]),B["NEW_CONTENT"])
        self.assertEqual(V.run(A.unsquashfs,"-cat",marked,FP),SYNTH)
        kernel,dtb=self.make_assets();work=self.w/"compose";work.mkdir()
        # Current Beta3 owner-local marker must be refused by the actual
        # existing OTA packager, even in qualification-only mode.
        import shutil
        inputs=self.w/"ota-inputs";inputs.mkdir()
        for rel,src in (("rootfs.squashfs",marked),("Image",kernel),(dtb.name,dtb)):
            shutil.copyfile(src,inputs/rel)
        ota=runpy.run_path(str(ROOT/"tools/duolite/package-ota.py"))["package"]
        with self.assertRaisesRegex(ValueError,"owner-local test root cannot"):
            ota(inputs,self.w/"never-ota",A.unsquashfs,True)
        self.assertFalse((self.w/"never-ota").exists())
        proof=M["assemble"](marked,kernel,dtb,self.w/"synthetic.img.gz",work,A.mkfs_fat)
        self.assertEqual(proof["raw_bytes"],V.SIZE);self.assertTrue(proof["no_donor_boot_bytes"])
        self.assertEqual(proof["boot"][V.KERNEL],M["identity"](kernel));self.assertEqual(proof["boot"][V.DTB],M["identity"](dtb))
        self.assertEqual(proof["ab"]["sha256"],R.digest(marked));self.assertTrue(proof["no_precreated_data_partition"])
        with V.local(work/"new-test.raw") as f:ids=V.layout(f);self.assertEqual(len(ids),3)
        self.assertEqual(R.digest(clean),manifest["clean_sha256"]);self.assertEqual(R.digest(owner),manifest["owner_sha256"])
    def test_current_assets_match_build_not_donor(self):
        kernel,dtb=self.make_assets();out=self.w/"work/out";images=out/"images";images.mkdir(parents=True)
        (images/"rootfs.squashfs").write_bytes(b"synthetic root placeholder")
        for f in (kernel,dtb):(images/f.name).write_bytes(f.read_bytes())
        build=out/"build/linux-custom";boot=build/"arch/arm64/boot";(boot/"dts/qcom").mkdir(parents=True)
        (boot/"Image").write_bytes(kernel.read_bytes());(boot/"dts/qcom"/dtb.name).write_bytes(dtb.read_bytes())
        (build/"include/config").mkdir(parents=True);(build/"include/config/kernel.release").write_text(B["KERNEL_RELEASE"]+"\n")
        (build/".config").write_text('CONFIG_EXTRA_FIRMWARE=""\n');(build/".stamp_built").touch()
        M["current_assets"](self.w/"work")
        (images/"Image").write_bytes(kernel.read_bytes()+b"changed")
        with self.assertRaisesRegex(ValueError,"kernel build output differs"):M["current_assets"](self.w/"work")
        (images/"Image").write_bytes(kernel.read_bytes())
        (build/".config").write_text('CONFIG_EXTRA_FIRMWARE="forbidden"\n')
        with self.assertRaisesRegex(ValueError,"kernel config/release"):M["current_assets"](self.w/"work")
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--unsquashfs",type=Path,required=True);p.add_argument("--mksquashfs",type=Path,required=True);p.add_argument("--mkfs-fat",type=Path,required=True)
    A,rest=p.parse_known_args();unittest.main(argv=[__file__]+rest)
