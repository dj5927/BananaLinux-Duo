#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""No block-device, loop device, or root privileges needed."""
import contextlib
import json
import os
from pathlib import Path
import struct
import subprocess
import sys
import tempfile
import unittest
import uuid
from dataclasses import replace
from unittest.mock import patch
import installer as i
import boot_profile as b

HERE=Path(__file__).resolve().parent

def make(path,parts=None,entries=128,gb=64):
    size=gb*i.GIB; sectors=size//i.SECTOR; n=entries*128//i.SECTOR
    mock_type='a19d880f-05fc-4d3b-a006-743f0f84911e'
    if parts is None:
        parts=(i.Partition(1,mock_type,str(uuid.uuid4()),2048,4095,0,'abl_a'),
               i.Partition(2,mock_type,str(uuid.uuid4()),4096,6143,0,'abl_b'),
               i.Partition(3,mock_type,str(uuid.uuid4()),6144,8191,0,'metadata'),
               i.Partition(4,i.BASIC,str(uuid.uuid4()),8192,sectors-2-n,0,'userdata'))
    g=i.GPT(sectors,2+n,sectors-2-n,str(uuid.uuid4()),entries,parts)
    with path.open('xb') as f:
        f.truncate(size)
        m=bytearray(512); m[450]=0xee; struct.pack_into('<II',m,454,1,min(sectors-1,0xffffffff)); m[510:512]=b'\x55\xaa'
        f.seek(0); f.write(m)
        for at,b in i.encode_gpt(g): f.seek(at*512); f.write(b)
        for p in parts:
            f.seek(p.start*512); f.write(('fixture data: '+p.name).encode())
    return g

class InstallerTests(unittest.TestCase):
    def setUp(self): self.temp=tempfile.TemporaryDirectory();self.d=Path(self.temp.name);self.src=self.d/'stock.img';self.g=make(self.src)
    def tearDown(self): self.temp.cleanup()
    def test_gpt_primary_backup(self): self.assertEqual(i.inspect_file(self.src),self.g)
    def test_128_gib_capacity(self):
        f=self.d/'large.img'; old=make(f,gb=128); self.assertEqual(i.inspect_file(f),old)
        g,_=i.plan(old,64); self.assertEqual(g.partitions[3].sectors,64*i.GIB//512); self.assertGreater(g.partitions[-1].sectors,50*i.GIB//512)
    def test_plan_partition_sizes_and_names(self):
        g,ud=i.plan(self.g,32); self.assertEqual(g.disk_id,self.g.disk_id);self.assertEqual(g.partitions[:3],self.g.partitions[:3]); self.assertEqual(g.partitions[3].id,ud.id)
        self.assertEqual(g.partitions[3].sectors,32*i.GIB//512);self.assertEqual([p.name for p in g.partitions[-4:]],list(i.LABELS));self.assertEqual([p.sectors for p in g.partitions[-4:-1]],[i.BOOT,i.ROOT,i.ROOT]);self.assertGreaterEqual(g.partitions[-1].sectors,i.MIN_DATA)
        self.assertLessEqual(g.partitions[-1].end,ud.end);self.assertEqual(len({p.id for p in g.partitions}),len(g.partitions))
    def test_bls_uuid_not_labels(self):
        g,_=i.plan(self.g,32); bls=i.boot_entries(g)
        for pos,slot in [(5,'a'),(6,'b')]:
            self.assertIn('root=PARTUUID='+g.partitions[pos].id,bls[f'loader/entries/banana-internal-{slot}.conf']);self.assertIn(f'linux /{slot}/Image',bls[f'loader/entries/banana-internal-{slot}.conf']);self.assertIn(i.DTB,bls[f'loader/entries/banana-internal-{slot}.conf'])
        self.assertEqual(len(bls),3)
    def test_offline_apply_and_protected_bytes(self):
        out=self.d/'out.img'; r=i.simulate(self.src,out,32);self.assertFalse(r['bootable']);self.assertEqual(r['input_fingerprint'],self.g.fingerprint());self.assertEqual(i.inspect_file(self.src),self.g)
        with self.src.open('rb') as a,out.open('rb') as b:
            for p in self.g.partitions[:3]: a.seek(p.start*512);b.seek(p.start*512);self.assertEqual(a.read(4096),b.read(4096))
            ud=self.g.partitions[3];a.seek(ud.start*512);b.seek(ud.start*512);self.assertNotEqual(a.read(64),b.read(64)); self.assertEqual(b.read(64),bytes(64))
        self.assertLess(out.stat().st_blocks*512,32*i.MIB)
        self.assertEqual(i.inspect_file(out).fingerprint(),r['output_fingerprint'])
    def test_never_overwrite_input_or_existing_output(self):
        out=self.d/'out.img';out.write_bytes(b'keep')
        for dst in (self.src,out):
            with self.assertRaises(OSError): i.simulate(self.src,dst,32)
        self.assertEqual(out.read_bytes(),b'keep')
    def test_symlink_and_dev_rejected(self):
        link=self.d/'symlink.img';link.symlink_to(self.src)
        for s in (link,Path('/dev/null')):
            with self.assertRaises(i.Refusal): i.inspect_file(s)
        with self.assertRaises(OSError): i.simulate(self.src,link,32)
    def test_mbr_invalid(self):
        with self.src.open('r+b') as f:f.seek(510);f.write(b'xx')
        with self.assertRaisesRegex(i.Refusal,'protective GPT'): i.inspect_file(self.src)
    def test_retroid_saturated_protective_mbr(self):
        with self.src.open('r+b') as f:f.seek(458);f.write(struct.pack('<I',0xffffffff))
        self.assertEqual(i.inspect_file(self.src),self.g)
        out=self.d/'retroid-saturated.img'
        i.simulate(self.src,out,32)
        with self.src.open('rb') as a,out.open('rb') as b:self.assertEqual(a.read(512),b.read(512))
    def test_invalid_mbr_geometry_still_refused(self):
        for start,count in [(2,0xffffffff),(1,12345),(0,self.g.sectors-1)]:
            with self.src.open('r+b') as f:f.seek(454);f.write(struct.pack('<II',start,count))
            with self.assertRaisesRegex(i.Refusal,'MBR bounds'):i.inspect_file(self.src)
    def vendor_88(self, userdata_start=8192):
        path=self.d/('vendor-'+str(userdata_start)+'.img')
        sectors=244285440
        parts=tuple(i.Partition(k,i.BASIC,str(uuid.uuid4()),40+(k-1)*2,40+(k-1)*2+1,0,'protected-'+str(k)) for k in range(1,87))
        parts+=(i.Partition(87,i.BASIC,str(uuid.uuid4()),userdata_start,sectors-34,0,'userdata'),)
        g=i.GPT(sectors,34,sectors-34,str(uuid.uuid4()),88,parts)
        with path.open('xb') as f:
            f.truncate(sectors*512); m=bytearray(512);m[450]=0xee;struct.pack_into('<II',m,454,1,0xffffffff);m[510:512]=b'\x55\xaa';f.write(m)
            for at,raw in i.encode_gpt(g):f.seek(at*512);f.write(raw)
            for p in parts[:-1]:f.seek(p.start*512);f.write(p.name.encode())
        return path,g
    def test_vendor_88_reserved_array_geometry(self):
        path,g=self.vendor_88(28990464); self.assertEqual(i.inspect_file(path),g)
        result,_=i.plan(g,32);self.assertEqual(result.entries,128);self.assertEqual(result.first,34);self.assertEqual(result.last,244285406);self.assertEqual(result.partitions[:86],g.partitions[:86]);self.assertEqual([p.number for p in result.partitions[-4:]],[88,89,90,91]);self.assertEqual(result.partitions[86].start,28990464);self.assertEqual(result.partitions[87].start%i.ALIGN,0);self.assertEqual(result.partitions[86].end+1,result.partitions[87].start)
    def test_vendor_88_image_growth_and_protected_readback(self):
        path,g=self.vendor_88(); out=self.d/'grown.img';res=i.simulate(path,out,32)
        self.assertFalse(res['bootable']);self.assertEqual(i.inspect_file(out).entries,128);self.assertEqual(i.inspect_file(out).partitions[:86],g.partitions[:86]);self.assertEqual(i.inspect_file(path),g)
        with path.open('rb') as f,out.open('rb') as h:self.assertEqual(f.read(512),h.read(512))
    def test_vendor_88_nonzero_padding_refuses_growth(self):
        path,g=self.vendor_88()
        for pad in (24,g.last+1+22):
            with path.open('r+b') as f:f.seek(pad*512);f.write(b'x')
            parsed=i.inspect_file(path);self.assertFalse(parsed.table_padding_zero)
            with self.assertRaisesRegex(i.Refusal,'padding'):i.plan(parsed,32)
            with path.open('r+b') as f:f.seek(pad*512);f.write(b'\0')
    def test_vendor_88_no_extra_reserved_space_refuses_growth(self):
        _,g=self.vendor_88(); reduced=replace(g,first=24,last=g.sectors-24)
        with self.assertRaisesRegex(i.Refusal,'insufficient free entries and reserved space'):i.plan(reduced,32)
    def test_corrupt_primary_header(self):
        with self.src.open('r+b') as f:f.seek(512+16);f.write(b'xxxx')
        with self.assertRaisesRegex(i.Refusal,'header CRC'):i.inspect_file(self.src)
    def test_corrupt_backup_table(self):
        with self.src.open('r+b') as f:f.seek((self.g.sectors-33)*512);f.write(b'xxxx')
        with self.assertRaisesRegex(i.Refusal,'table CRC'):i.inspect_file(self.src)
    def test_both_valid_but_disagree(self):
        modified=replace(self.g,partitions=(replace(self.g.partitions[0],name='wrong'),*self.g.partitions[1:]))
        with self.src.open('r+b') as f:
            for at,b in i.encode_gpt(modified)[2:]:f.seek(at*512);f.write(b)
        with self.assertRaisesRegex(i.Refusal,'disagree'):i.inspect_file(self.src)
    def test_duplicate_or_missing_userdata(self):
        for parts in [self.g.partitions[:-1],(replace(self.g.partitions[0],name='userdata'),*self.g.partitions[1:])]:
            with self.assertRaisesRegex(i.Refusal,'exactly one'):i.plan(replace(self.g,partitions=parts),32)
    def test_unknown_trailing_partition(self):
        ud=self.g.partitions[-1];p=i.Partition(9,i.LINUX,str(uuid.uuid4()),ud.end-1023,ud.end,0,'vendor-extra')
        with self.assertRaisesRegex(i.Refusal,'trailing'):i.plan(replace(self.g,partitions=(*self.g.partitions[:-1],replace(ud,end=p.start-1),p)),32)
    def test_prior_Linux_saves_always_refused(self):
        g,_=i.plan(self.g,32)
        with self.assertRaisesRegex(i.Refusal,'prior Linux'):i.plan(g,16)
    def test_small_android_or_leftover(self):
        for n in (0,1,7,64,63,60,8.5):
            with self.assertRaises(i.Refusal):i.plan(self.g,n)
    def test_unaligned_userdata(self):
        p=replace(self.g.partitions[-1],start=8193)
        with self.assertRaisesRegex(i.Refusal,'not 4 KiB-aligned'):i.plan(replace(self.g,partitions=(*self.g.partitions[:-1],p)),32)
    def test_no_gpt_entries_left(self):
        ud=replace(self.g.partitions[-1],number=126)
        with self.assertRaisesRegex(i.Refusal,'insufficient free entries'):i.plan(replace(self.g,partitions=(*self.g.partitions[:-1],ud)),32)
    def test_overlap_and_duplicate_uuid_refused(self):
        for p in [replace(self.g.partitions[0],end=5000),replace(self.g.partitions[0],id=self.g.partitions[1].id)]:
            altered=replace(self.g,partitions=(p,*self.g.partitions[1:]))
            with self.src.open('r+b') as f:
                for at,b in i.encode_gpt(altered):f.seek(at*512);f.write(b)
            with self.assertRaises(i.Refusal):i.inspect_file(self.src)
    def test_both_internal_slots_and_fail_closed(self):
        g,_=i.plan(self.g,32); boot,a,c,data=g.partitions[-4:]
        for root,inactive,slot in [(a,c,'a'),(c,a,'b')]:
            kwargs=dict(compatible=i.COMPAT,kind='MMC',parent='mmcblk1',running_root=root.id,boot=boot.id,data=data.id,cmdline='root=PARTUUID='+root.id+' ro',data_writable=True,boot_readonly=True,inactive_mounted=False)
            r=b.resolve(g,**kwargs); self.assertEqual(r['slot'],slot);self.assertEqual(r['inactive_uuid'],inactive.id);self.assertFalse(r['update_enabled'])
            for bad in [dict(compatible={'qcom,sm7750','retroidpocket,duolite-plus'}),dict(kind='SD'),dict(running_root=str(uuid.uuid4())),dict(data=self.g.partitions[3].id),dict(boot=str(uuid.uuid4())),dict(cmdline='root=PARTLABEL=banana-root-a'),dict(cmdline=kwargs['cmdline']+' root=PARTUUID='+inactive.id),dict(boot_readonly=False),dict(data_writable=False),dict(inactive_mounted=True)]:
                with self.subTest(bad=bad),self.assertRaises(i.Refusal): b.resolve(g,**(kwargs|bad))
    def test_stock_layout_refused_by_internal_boot_profile(self):
        with self.assertRaises(i.Refusal): b.resolve(self.g,compatible=i.COMPAT,kind='MMC',parent='mmcblk1',running_root='x',boot='x',data='x',cmdline='root=PARTUUID=x',data_writable=True,boot_readonly=True,inactive_mounted=False)
    def test_cli_real_entrypoint_and_non_target_refusal(self):
        cli=[sys.executable,str(HERE/'installer.py')]
        r=subprocess.run(cli+['plan-image',str(self.src),'--android-gib','32'],capture_output=True,check=True,text=True)
        self.assertEqual(json.loads(r.stdout)['mode'],'simulation-only')
        r=subprocess.run(cli+['inspect-live'],capture_output=True,text=True)
        self.assertEqual(r.returncode,2); self.assertIn('refused',r.stderr)
        r=subprocess.run(cli+['simulate',str(self.src),str(self.d/'out2.img'),'--android-gib','32'],capture_output=True,text=True,check=True)
        self.assertFalse(json.loads(r.stdout)['bootable'])

if __name__=='__main__':unittest.main(verbosity=2)
