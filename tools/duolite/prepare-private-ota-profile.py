#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Prepare owner-local test profile files after exact fresh-root review.

No image, device or repository mutation. New real keys are generated only
when explicitly requested with an independently reviewed actual candidate and
supervised disposable-SD/backup acknowledgement. Never upload the output.
"""
import argparse
import hashlib
from pathlib import Path
import secrets
import stat
import subprocess
import tempfile
from importlib.machinery import SourceFileLoader
from importlib.util import module_from_spec,spec_from_loader


ROOT=Path(__file__).resolve().parents[2]
s=spec_from_loader("private_policy",SourceFileLoader("private_policy",str(ROOT/"system/rootfs/usr/libexec/banana/duolite-private-ota-policy")))
p=module_from_spec(s);s.loader.exec_module(p)
REVIEW="duolite-private-owner-supervised-profile-review-v1"


def file_record(f):
    p.need(f.is_file() and not f.is_symlink() and f.resolve()==f.absolute(),"ordinary exact input file required")
    with f.open("rb") as a:h=hashlib.file_digest(a,"sha256").hexdigest()
    return {"bytes":f.stat().st_size,"sha256":h}


def cat(tool,root,rel):return subprocess.check_output([tool,"-cat",root,rel],stderr=subprocess.DEVNULL,timeout=60)


def prepare(a):
    p.need(a.ack_supervised_disposable_sd_test,"explicit supervised external disposable SD and backup acknowledgement required")
    source=file_record(a.source_receipt);fw=file_record(a.owner_firmware_receipt);root=file_record(a.candidate_root)
    p.need(0<root["bytes"]<=p.ota.MAX_ROOT and p.ota.version_key(a.release),"wrong candidate root/release")
    for rel,value in (("etc/banana/board",b"duolite\n"),("etc/banana/update-family",p.ota.FAMILY),("etc/banana/release",(a.release+"\n").encode()),("etc/banana/owner-local-test-only",p.OWNER_MARKER)):
        p.need(cat(a.unsquashfs,a.candidate_root,rel)==value,"candidate is not actual complete owner-local test root")
    for rel in ("etc/banana/owner-root-incomplete","etc/banana/update-enabled","etc/banana/private-ota-enabled","etc/banana/private-ota-identity.json","etc/banana/private-ota-public.pem"):
        got=subprocess.run([a.unsquashfs,"-ls",a.candidate_root,rel],capture_output=True,timeout=60)
        p.need(("squashfs-root/"+rel).encode() not in got.stdout.splitlines(),"unexpected prior enable/profile marker")
        p.need(subprocess.run([a.unsquashfs,"-cat",a.candidate_root,rel],capture_output=True,timeout=60).returncode!=0,"unexpected prior enable/profile marker")
    # Require exact reviewed updater/helper source bytes and actual target
    # OpenSSL CLI presence before generating any real owner key.
    for name in ("duolite-private-ota-policy","update-duolite-rgds"):
        rel="usr/libexec/banana/"+name
        p.need(p.sha(cat(a.unsquashfs,a.candidate_root,rel))==file_record(ROOT/"system/rootfs"/rel)["sha256"],"actual combined root missing reviewed signed OTA code")
    openssl=cat(a.unsquashfs,a.candidate_root,"usr/bin/openssl")
    p.need(len(openssl)>20 and openssl[:6]==b"\x7fELF\x02\x01" and int.from_bytes(openssl[18:20],"little")==183,"actual target OpenSSL CLI missing/not AArch64")
    raw=p.regular_bytes(a.review_receipt,16384)
    p.need(p.SHA.fullmatch(a.review_sha256) and p.sha(raw)==a.review_sha256,"independently reviewed actual input SHA required")
    want={"schema":REVIEW,"mode":p.MODE,"board":p.BOARD,"family":p.FAMILY,"layout":p.LAYOUT,"release":a.release,
          "candidate_root":root,"source_receipt_sha256":source["sha256"],"owner_firmware_receipt_sha256":fw["sha256"],
          "public_distribution_approved":False,"owner_supervised_test_only":True,"backup_disposable_external_sd_confirmed":True}
    p.need(p.parse(raw)==want,"review does not bind exact candidate root, owner receipts and supervised test acknowledgement")
    old=None
    if a.current_identity or a.current_public_key:
        p.need(a.current_identity and a.current_public_key and not a.new_owner_key,"provide both previous owner identity/key or explicitly create new key")
        old=p.immutable_identity(p.regular_bytes(a.current_identity,16384));pub=p.regular_bytes(a.current_public_key,4096)
        p.need(p.ota.version_key(a.release)>p.ota.version_key(old["release"]),"not a newer private owner profile")
    else:p.need(a.new_owner_key,"explicit new owner private key request required")
    out=a.out.absolute()
    p.need(not out.exists() and not out.is_symlink() and out.parent.resolve()==out.parent,"fresh private owner-only directory required")
    out.mkdir(mode=0o700)
    if old is None:
        private=out/"OWNER-PRIVATE-KEY.pem"
        p.ssl(["genpkey","-algorithm","ED25519","-out",str(private)])
        private.chmod(0o600)
        pub=p.ssl(["pkey","-in",str(private),"-pubout"],out=True)
        owner=secrets.token_hex(16)
    else:owner=old["owner_id"]
    with tempfile.TemporaryDirectory(prefix=".private-key-check-",dir=out) as tmp:
        fp=p.key_fingerprint(pub,Path(tmp))
    if old is not None:p.need(fp==old["key_sha256"],"wrong prior owner public key")
    identity={"schema":p.IDENTITY_SCHEMA,"mode":p.MODE,"board":p.BOARD,"family":p.FAMILY,"layout":p.LAYOUT,
              "owner_id":owner,"release":a.release,"key_sha256":fp,"source_receipt_sha256":source["sha256"],"owner_firmware_receipt_sha256":fw["sha256"]}
    overlay=out/"root-profile/etc/banana";overlay.mkdir(parents=True)
    for name,data in (("private-ota-identity.json",p.canonical(identity)),("private-ota-public.pem",pub),("private-ota-enabled",p.MARKER)):
        path=overlay/name;path.write_bytes(data);path.chmod(0o444)
    (out/"PRIVATE-OWNER-ONLY.txt").write_text("Root profile files only, no physical boot or rollback claim. Never upload the private key or owner firmware. Include root-profile files root-owned 0444 in a newly reviewed supervised disposable external SD image only, preserve original owner-test marker and absent public update-enabled. Keep the private signing key on the owner PC, separate from the image.\n")
    print("Private owner test profile prepared, not inserted into any image or device.")


if __name__=="__main__":
    a=argparse.ArgumentParser(description=__doc__)
    for name in ("candidate-root","source-receipt","owner-firmware-receipt","review-receipt","out"):
        a.add_argument("--"+name,type=Path,required=True)
    a.add_argument("--release",required=True);a.add_argument("--review-sha256",required=True);a.add_argument("--unsquashfs",default="unsquashfs")
    a.add_argument("--current-identity",type=Path);a.add_argument("--current-public-key",type=Path);a.add_argument("--new-owner-key",action="store_true")
    a.add_argument("--ack-supervised-disposable-sd-test",action="store_true")
    try:prepare(a.parse_args())
    except (OSError,ValueError,TypeError,KeyError,subprocess.SubprocessError) as e:a.exit(1,"Private owner OTA profile refused: "+str(e)+"\n")
