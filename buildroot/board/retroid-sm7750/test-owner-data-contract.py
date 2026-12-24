#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
import importlib.util
import pathlib
import struct
import unittest
s=importlib.util.spec_from_file_location("contract",pathlib.Path(__file__).with_name("owner-data-contract.py"))
c=importlib.util.module_from_spec(s);s.loader.exec_module(c)
def fixture(model, card_sectors=None):
    parts=c.planned_layout(card_sectors)
    mbr=bytearray(512);mbr[510:]=b"\x55\xaa";struct.pack_into("<I",mbr,440,c.STAMPS[model])
    for i,(boot,t,start,n) in enumerate(parts):
        at=446+i*16;mbr[at]=boot;mbr[at+4]=t;struct.pack_into("<II",mbr,at+8,start,n)
    b=bytearray(12*512);b[:11]=b"\xeb\x76\x90EXFAT   ";b[510:512]=b"\x55\xaa"
    for i in range(1,9):b[i*512+508:(i+1)*512]=b"\0\0\x55\xaa"
    struct.pack_into("<QQIIIII",b,64,parts[-1][2],parts[-1][3],128,4096,8192,523264,2)
    struct.pack_into("<HH",b,104,0x100,0);b[108:111]=bytes((9,3,1))
    b[11*512:]=struct.pack("<I",c.checksum(b[:11*512]))*128
    return mbr,b+b
class Tests(unittest.TestCase):
    def test_two_models(self):
        for model in c.STAMPS:
            m,b=fixture(model);self.assertFalse(c.validate(m,b,model,c.END*512)["runtime_admitted"])
    def test_wrong_model(self):
        m,b=fixture("retroid-duo")
        with self.assertRaises(ValueError):c.validate(m,b,"retroid-duo-lite-plus",c.END*512)
    def test_overlap(self):
        m,b=fixture("retroid-duo");struct.pack_into("<I",m,446+48+8,7319551)
        with self.assertRaises(ValueError):c.validate(m,b,"retroid-duo",c.END*512)
    def test_wrong_size(self):
        m,b=fixture("retroid-duo")
        with self.assertRaises(ValueError):c.validate(m,b,"retroid-duo",c.END*512+512)
    def test_dirty(self):
        m,b=fixture("retroid-duo");b[106]=2
        with self.assertRaises(ValueError):c.validate(m,b,"retroid-duo",c.END*512)
    def test_bad_checksum(self):
        m,b=fixture("retroid-duo");b[100]^=1
        with self.assertRaises(ValueError):c.validate(m,b,"retroid-duo",c.END*512)
    def test_backup_offset(self):
        m,b=fixture("retroid-duo");b[12*512+64]^=1
        with self.assertRaises(ValueError):c.validate(m,b,"retroid-duo",c.END*512)
    def test_larger_planned_card(self):
        capacity=62500000
        m,b=fixture("retroid-duo",capacity)
        result=c.validate(m,b,"retroid-duo",capacity*512,capacity)
        self.assertEqual(result["data_start_lba"],c.PARTS[-1][2])
        self.assertLess(capacity-result["data_start_lba"]-result["data_sectors"],2048)
        with self.assertRaises(ValueError):c.validate(m,b,"retroid-duo",capacity*512)
    def test_out_of_range(self):
        for n in (c.END-1,0x100000000):
            with self.assertRaises(ValueError):c.planned_layout(n)
    def test_device_rejected(self):
        with self.assertRaises(ValueError):c.check_image("/dev/null","retroid-duo")
if __name__=="__main__":unittest.main()
