#!/usr/bin/env python3
"""Offline CI policy tests and actual tiny compressed clean component (not owner firmware)."""
import argparse,importlib.util,json,os,subprocess,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
from shutil import _ntuple_diskusage

ROOT=Path(__file__).resolve().parents[2]
def load(filename,name):
    s=importlib.util.spec_from_file_location(name,ROOT/"tools/duolite"/filename)
    m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
CI=load("owner-clean-ci.py","ci")
Q=load("qualify-owner-clean-component.py","qualifier")
class Policy(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory(prefix="owner-clean-ci-")
        self.addCleanup(self.tmp.cleanup);self.w=Path(self.tmp.name).resolve()
    def test_private(self):
        CI.private_event({"repository":{"full_name":CI.REPO,"private":True}})
        for repo in ({"full_name":CI.REPO,"private":False},{"full_name":"different/private","private":True},
                     {"full_name":CI.REPO,"private":True,"visibility":"public"},{}):
            with self.assertRaises(ValueError):CI.private_event({"repository":repo})
        event=self.w/"event.json";event.write_text(json.dumps({"repository":{"full_name":CI.REPO,"private":True}}))
        with patch.dict(os.environ,{"GITHUB_REPOSITORY":CI.REPO,"GITHUB_REF":"refs/heads/main","GITHUB_EVENT_NAME":"workflow_dispatch"}):
            CI.private_check(event,False)
            with patch.dict(os.environ,{"GITHUB_REF":"refs/heads/dev"}):
                with self.assertRaises(ValueError):CI.private_check(event,False)
    def closure(self):
        dl=self.w/"dl";ccache=self.w/"ccache"
        ordinary=self.w/"ordinary";clean=self.w/"clean";info=self.w/"info"
        packages={"linux","host-squashfs","banana-ui"}
        ordinary.write_text("PACKAGES="+" ".join(sorted(packages|CI.REMOVED))+"\n")
        clean.write_text("PACKAGES="+" ".join(sorted(packages))+"\nDL_DIR="+str(dl)+"\nBR2_CCACHE_DIR="+str(ccache)+"\n")
        detail={n:{"dependencies":[]} for n in packages|{"rootfs-squashfs"}}
        info.write_text(json.dumps(detail))
        result=self.w/"closure.json"
        CI.closure(ordinary,clean,info,dl,ccache,result)
        return ordinary,clean,info,dl,ccache,result
    def test_closure(self):
        a,b,c,d,e,o=self.closure()
        detail=json.loads(c.read_text());detail["banana-ui"]["dependencies"]=["linux-firmware"]
        c.write_text(json.dumps(detail))
        with self.assertRaisesRegex(ValueError,"forbidden transitive"):CI.closure(a,b,c,d,e,self.w/"bad")
        detail["banana-ui"]["dependencies"]=[]
        detail["banana-ui"]["downloads"]=[{"source":"disguised.tar.gz","uris":["https://github.com/ROCKNIX/extra-firmware/archive/x"]}]
        c.write_text(json.dumps(detail))
        with self.assertRaisesRegex(ValueError,"forbidden firmware archive"):CI.closure(a,b,c,d,e,self.w/"bad")
        detail["banana-ui"]["downloads"]=[];c.write_text(json.dumps(detail))
        b.write_text(b.read_text().replace("banana-ui","unexpected"))
        with self.assertRaisesRegex(ValueError,"unexpected clean"):CI.closure(a,b,c,d,e,self.w/"bad")
    def test_cache(self):
        root=self.w/"cache";dl=root/"dl";dl.mkdir(parents=True);(root/"ccache").mkdir()
        CI.cache_audit(root)
        forbidden=dl/"rocknix-extra-firmware";forbidden.mkdir()
        with self.assertRaisesRegex(ValueError,"forbidden firmware download"):CI.cache_audit(root)
        forbidden.rmdir()
        (dl/"outside").symlink_to(self.w)
        with self.assertRaisesRegex(ValueError,"symlink escapes"):CI.cache_audit(root)
        (dl/"outside").unlink()
        # No real firmware: synthetic exact whole-file policy surrogate.
        synthetic=b"SYNTHETIC OWNER FIRMWARE NOT REAL";payload=dl/"renamed";payload.write_bytes(synthetic)
        import hashlib
        fake={"firmware":[{"bytes":len(synthetic),"sha256":hashlib.sha256(synthetic).hexdigest()}]}
        with patch.object(CI,"bounded_json",return_value=fake):
            with self.assertRaisesRegex(ValueError,"exact raw owner"):CI.cache_audit(root)
    def test_stage_real_compressed_fixture(self):
        _,_,_,_,_,closure=self.closure()
        source=self.w/"src";source.mkdir()
        subprocess.run(["git","-C",str(source),"init","-q"],check=True)
        (source/"fixture").write_text("synthetic source only")
        subprocess.run(["git","-C",str(source),"add","fixture"],check=True)
        subprocess.run(["git","-C",str(source),"-c","user.name=Fixture","-c","user.email=fixture@example.invalid","commit","-qm","fixture"],check=True)
        head=CI.git(source,"rev-parse","HEAD")
        build=self.w/"build";config=Q.C.generate(build,Q.C.PRIVATE.read_text());(build/".config").write_text(config.read_text())
        kernel=build/"build/linux-custom";kernel.mkdir(parents=True);(kernel/".config").write_text('CONFIG_EXTRA_FIRMWARE=""\n')
        images=build/"images";images.mkdir()
        payload=self.w/"payload";etc=payload/"etc/banana";etc.mkdir(parents=True)
        for k,v in (("board","duolite"),("update-family",Q.R.FAMILY),("release",Q.R.VERSION),
                    ("owner-root-incomplete","duolite-owner-clean-root-not-bootable-v1")):
            (etc/k).write_text(v+"\n")
        for item in json.loads((ROOT/"tools/duolite/owner-alpha6-firmware-policy.json").read_text())["firmware"]:
            (payload/item["path"]).parent.mkdir(parents=True,exist_ok=True)
        root=images/"rootfs.squashfs"
        subprocess.run([str(ARGS.mksquashfs),str(payload),str(root),"-comp","lz4","-all-root","-processors","1",
                        "-mem","64M","-no-progress","-mkfs-time","0","-all-time","0"],check=True,stdout=subprocess.DEVNULL)
        proof=self.w/"proof"
        with patch.object(Q.shutil,"disk_usage",return_value=_ntuple_diskusage(8*1024**3,0,8*1024**3)):
            Q.qualify(build,proof,ARGS.unsquashfs,8*1024**2)
        with patch.dict(os.environ,{"GITHUB_SHA":head,"GITHUB_RUN_ID":"123","GITHUB_RUN_ATTEMPT":"1"}):
            target=self.w/"transfer";CI.stage(build,target,proof,closure,source,ARGS.buildroot)
            self.assertEqual({x.name for x in target.iterdir()},CI.ARTIFACT_NAMES)
            r=json.loads((target/"receipt.json").read_text())
            self.assertEqual(r["source_commit"],head);self.assertEqual(r["workflow_run_id"],"123");self.assertEqual(r["clean_sha256"],CI.digest(root))
            self.assertFalse(r["public_distribution_approved"]);self.assertFalse(r["ota_enabled"])
            self.assertFalse(r["corresponding_source_and_all_runtime_licenses_reviewed"])
            (images/"banana-duolite.img").touch()
            with self.assertRaisesRegex(ValueError,"factory"):CI.stage(build,self.w/"bad",proof,closure,source,ARGS.buildroot)
            (images/"banana-duolite.img").unlink();root.write_bytes(b"tampered")
            with self.assertRaisesRegex(ValueError,"mismatch"):CI.stage(build,self.w/"bad",proof,closure,source,ARGS.buildroot)
            self.assertFalse((self.w/"bad").exists())
if __name__=="__main__":
    p=argparse.ArgumentParser()
    for n in ("buildroot","mksquashfs","unsquashfs"):p.add_argument("--"+n,type=Path,required=True)
    ARGS=p.parse_args();unittest.main(argv=[__file__],verbosity=2)
