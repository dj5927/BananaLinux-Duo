"""Read trusted private build outputs. Never mount or write the original ESP."""
from pathlib import Path
import gzip
import struct
import hashlib
import json
import stat
import subprocess

def inputs(esp, build):
    def need(ok):
        if not ok:
            raise ValueError("unexpected lab payload")
    def fetch(name):
        return subprocess.check_output(["mtype", "-i", str(esp), "::/"+name])
    need(stat.S_ISREG(esp.stat().st_mode) and esp.stat().st_size==1026048*512)
    receipt=json.loads((build/"lab-receipt.json").read_bytes())
    need(receipt["physical_tested"] is False)
    result={}
    programs=[]
    pins=[]
    for slot,entry,ram in (("a","banana-beta3-sm7750-shared","initramfs"),
                           ("b","banana-sm7750-recovery","recovery")):
        body=fetch("loader/entries/"+entry+".conf")
        rows=body.decode().splitlines()
        need(len(rows)==5 and rows[0].endswith(" "+slot.upper()+" PRIVATE UNTESTED"))
        need(rows[1:]==["version 7.2.6","linux /ostree/banana-beta3/vmlinuz-7.2.6",
                        "initrd /ostree/banana-beta3/"+ram+"-7.2.6.img",
                        "options ro banana.sm7750.shared-owner-test=1 efi_pstore.pstore_disable=1 root=PARTUUID=534d3431-03"])
        image=build/(slot.upper()+".sqfs")
        need(stat.S_ISREG(image.stat().st_mode))
        with image.open("rb") as f:
            digest=hashlib.file_digest(f,"sha256").hexdigest()
        need(receipt[slot.upper()]==[image.stat().st_size,digest])
        program=(build/"boot"/f"init23-{ord(slot.upper())}.arm").read_bytes()
        archive=gzip.decompress(fetch(rows[3].split()[1][1:]))
        need(program.startswith(b"\x7fELF") and archive.count(program)==1)
        programs.append(program)
        pins.append(struct.pack("<c7xQ32s",slot.upper().encode(),image.stat().st_size,bytes.fromhex(digest)))
        result[slot]=(body,digest)
    need(result["a"][1]!=result["b"][1])
    check_pair(programs,pins)
    return result


def check_pair(programs,pins):
    if len(programs)!=2 or len(pins)!=2 or programs[0]==programs[1] or pins[0]==pins[1]:
        raise ValueError("expected distinct boot programs and root pins")
    for program in programs:
        if any(program.count(pin)!=1 for pin in pins):
            raise ValueError("missing or ambiguous root pin in boot program")
