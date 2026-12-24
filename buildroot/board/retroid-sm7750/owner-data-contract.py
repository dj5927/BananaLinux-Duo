#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Read-only regular-file prototype for a distinct SM7750 persistent-data profile.

Never opens a block device, mounts, repairs, or produces a runtime admission receipt.
The exFAT boot checks are structural only, not a filesystem content validation.
"""
import argparse
import os
import stat
import struct
import json

SECTOR = 512
STAMPS = {"retroid-duo": 0x42453331, "retroid-duo-lite-plus": 0x42453332}
PARTS = ((0x80, 0x0c, 2048, 1026048),
         (0, 0xda, 1028096, 2097152),
         (0, 0xda, 3125248, 4194304),
         (0, 0x07, 7319552, 4194304))
END = PARTS[-1][2] + PARTS[-1][3]
def need(test, message):
    if not test:
        raise ValueError(message)
def checksum(region):
    val = 0
    for i, byte in enumerate(region):
        if i not in (106, 107, 112):
            val = (((val >> 1) | ((val & 1) << 31)) + byte) & 0xffffffff
    return val
def planned_layout(card_sectors=None):
    if card_sectors is None:
        return PARTS
    need(isinstance(card_sectors,int) and END <= card_sectors <= 0xffffffff, "unsupported planned MBR capacity")
    # Keep the fixed start and align the end down to 1 MiB, at most 2047 sectors unused.
    return PARTS[:-1]+((0,0x07,PARTS[-1][2],(card_sectors//2048)*2048-PARTS[-1][2]),)
def validate_region(boot, data_part=PARTS[-1]):
    need(len(boot)==12*SECTOR, "short exFAT boot region")
    need(boot[:11]==b"\xeb\x76\x90EXFAT   " and not any(boot[11:64]), "not exFAT")
    need(boot[510:512]==b"\x55\xaa", "boot signature")
    need(all(boot[i*SECTOR+508:(i+1)*SECTOR]==b"\0\0\x55\xaa" for i in range(1,9)), "extended signature")
    offset, length, fat, fatlen, heap, clusters, root = struct.unpack_from("<QQIIIII", boot, 64)
    revision, flags = struct.unpack_from("<HH", boot, 104)
    shifts, cluster_shift, fats = boot[108:111]
    need((offset,length)==data_part[2:], "wrong data partition offset/length")
    need(shifts==9 and 0<=cluster_shift<=16 and fats==1 and revision==0x100, "unsupported data geometry")
    need(flags==0 and (boot[112]<=100 or boot[112]==255), "dirty or failed exFAT; do not repair automatically")
    need(24<=fat<=heap and 0<fatlen<=heap-fat and clusters>=1 and fatlen*SECTOR >= (clusters+2)*4, "invalid FAT geometry")
    need(heap+clusters*(1<<cluster_shift)<=length and 2<=root<=clusters+1, "invalid cluster geometry")
    need(boot[11*SECTOR:]==struct.pack("<I",checksum(boot[:11*SECTOR]))*(SECTOR//4), "exFAT checksum mismatch")
    return (offset,length,fat,fatlen,heap,clusters,root,revision,shifts,cluster_shift,fats)
def validate(mbr, boot, model, image_size, card_sectors=None):
    layout=planned_layout(card_sectors)
    data_part=layout[-1]
    need(model in STAMPS, "unknown model")
    need(image_size==(END if card_sectors is None else card_sectors)*SECTOR, "wrong image size")
    need(len(mbr)==SECTOR and mbr[510:512]==b"\x55\xaa", "MBR signature")
    need(struct.unpack_from("<I",mbr,440)[0]==STAMPS[model], "wrong model stamp")
    entries=[]
    for i in range(4):
        entry=mbr[446+i*16:462+i*16]
        entries.append((entry[0], entry[4], *struct.unpack_from("<II",entry,8)))
    need(tuple(entries)==layout, "unexpected MBR layout")
    need(len(boot)==24*SECTOR, "short exFAT header")
    need(validate_region(boot[:12*SECTOR],data_part)==validate_region(boot[12*SECTOR:],data_part), "main/backup exFAT geometry mismatch")
    return {"scope":"regular-file geometry and boot-region checks only", "model":model,
            "data_partuuid":f"{STAMPS[model]:08x}-04", "data_start_lba":PARTS[-1][2],
            "data_sectors":data_part[3], "image_bytes":image_size,
            "runtime_admitted":False,"filesystem_content_verified":False}
def check_image(path,model,card_sectors=None):
    fd=os.open(path,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK)
    try:
        info=os.fstat(fd)
        need(stat.S_ISREG(info.st_mode), "only ordinary regular image files accepted")
        return validate(os.pread(fd,SECTOR,0),os.pread(fd,24*SECTOR,PARTS[-1][2]*SECTOR),model,info.st_size,card_sectors)
    finally:
        os.close(fd)
if __name__=="__main__":
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--model",required=True,choices=STAMPS)
    ap.add_argument("--image",required=True)
    ap.add_argument("--planned-card-sectors", type=int, help="explicit larger regular-file image capacity, not a device or resize request")
    args=ap.parse_args()
    print(json.dumps(check_image(args.image,args.model,args.planned_card_sectors),sort_keys=True))
