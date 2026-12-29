#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
import copy
import pathlib
import subprocess
import tempfile
import unittest
from unittest.mock import patch
import installer as i
import runtime_probe as r
import stage_root as s
import assemble_test_disk as a
import os
from test_installer import make

class RuntimeTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory(); self.dir=pathlib.Path(self.tmp.name); self.old=make(self.dir/'base.img');self.g,_=i.plan(self.old,32)
        self.parent='mmcblk1';self.rec=[dict(number=p.number,name=self.parent+'p'+str(p.number),parent=self.parent,dev='179:'+str(p.number),start=p.start,size=p.sectors,id=p.id,label=p.name,holders=False) for p in self.g.partitions]
        self.parts={p.name:p for p in self.g.partitions};self.a=self.parts[i.LABELS[1]];self.b=self.parts[i.LABELS[2]];self.boot=self.parts[i.LABELS[0]];self.data=self.parts[i.LABELS[3]]
    def tearDown(self): self.tmp.cleanup()
    def row(self,part,mount,typ='squashfs',opts='ro,relatime'):
        return '30 1 179:'+str(part.number)+' / '+mount+' '+opts+' - '+typ+' /dev/mmcblk1p'+str(part.number)+' '+opts+'\n'
    def args(self,slot='a',stage='before'):
        root=self.a if slot=='a' else self.b
        mi=self.row(root,'/')+'31 30 0:9 / /dev rw - devtmpfs devtmpfs rw\n'
        if stage=='after':mi+=self.row(self.boot,'/boot','vfat')+self.row(self.data,'/data','exfat','rw,noatime')
        return dict(compatible=i.COMPAT,kind='MMC',parent=self.parent,cmdline='root=PARTUUID='+root.id+' ro',records=copy.deepcopy(self.rec),mountinfo=mi,stage=stage)
    def test_pre_post_both_slots(self):
        for slot in ('a','b'):
            for stage in ('before','after'):
                v=r.validate(self.g,**self.args(slot,stage));self.assertEqual(v['slot'],slot);self.assertEqual(v['boot'],'/dev/mmcblk1p5');self.assertEqual(v['data'],'/dev/mmcblk1p8');self.assertFalse(v['update_enabled'])
    def test_wrong_parent_geometry_identity_holders(self):
        for field,val in [('parent','mmcblk0'),('start',0),('size',42),('id','wrong'),('label','userdata'),('holders',True)]:
            a=self.args();rec=next(x for x in a['records'] if x['number']==self.data.number);rec[field]=val
            with self.subTest(field=field),self.assertRaises(i.Refusal):r.validate(self.g,**a)
    def test_sd_or_wrong_board_declines(self):
        for overrides in [dict(kind='SD'),dict(compatible={'retroidpocket,duolite-plus','qcom,sm7750'}),dict(cmdline='root=PARTLABEL=banana-root-a')]:
            with self.assertRaises(i.Refusal):r.validate(self.g,**(self.args()|overrides))
    def test_internal_userdata_or_inactive_already_mounted_refuses(self):
        for part in (self.old.partitions[-1],self.b):
            a=self.args();a['mountinfo']+=self.row(part,'/mnt','ext4','rw')
            with self.assertRaises(i.Refusal):r.validate(self.g,**a)
    def test_other_device_data_and_bad_formats_refused(self):
        a=self.args(stage='after')
        for mi in [a['mountinfo'].replace('/data rw','/data ro'),a['mountinfo'].replace('exfat','ext4'),a['mountinfo'].replace('179:'+str(self.data.number)+' / /data','179:999 / /data'),a['mountinfo']+self.row(self.boot,'/boot','vfat')]:
            with self.assertRaises(i.Refusal):r.validate(self.g,**(a|{'mountinfo':mi}))
    def test_premount_foreign_mount_refused(self):
        a=self.args();a['mountinfo']+='40 1 0:12 / /boot rw - tmpfs tmpfs rw\n'
        with self.assertRaises(i.Refusal):r.validate(self.g,**a)
    def test_sparse_copy_and_readback_refuses_stray_destination_bytes(self):
        src=self.dir/'sparse-src.img';dst=self.dir/'sparse-dst.img';size=4*1024*1024;offset=1024*1024
        with src.open('xb') as f:f.truncate(size);f.seek(4096);f.write(b'fixture');f.seek(size-4096);f.write(b'end')
        with dst.open('xb') as f:f.truncate(size+2*offset)
        sf=os.open(src,os.O_RDONLY);df=os.open(dst,os.O_RDWR)
        try:
            a.copy_payload(sf,df,offset,size);a.verify_payload(sf,df,offset,size)
            os.pwrite(df,b'bad',offset+size//2)
            with self.assertRaisesRegex(i.Refusal,'readback mismatch'):a.verify_payload(sf,df,offset,size)
        finally:os.close(sf);os.close(df)
    def test_rcS_patch_boundary_and_no_firstboot(self):
        src=b'#!/bin/sh\n'+s.BEGIN+b"'error'\nDISK=/dev/mmcblk0\n/usr/libexec/banana/firstboot x\n"+s.END+b'echo done\n'
        with self.assertRaises(i.Refusal):s.patch_rc(src)
        with patch.object(s,'RC_SHA',s.sha(src)):
            changed=s.patch_rc(src);self.assertTrue(changed.startswith(b'#!/bin/sh'));self.assertTrue(changed.endswith(b'echo done\n'));self.assertNotIn(b'firstboot',changed.replace(b'no firstboot',b''));self.assertNotIn(b'/dev/mmcblk0',changed)
            p=self.dir/'rcS';p.write_bytes(changed);subprocess.run(['sh','-n',str(p)],check=True)
    def test_pseudo_edit_leaves_unmodified_blob_and_metadata(self):
        orig=self.dir/'orig.pf';new=self.dir/'new.pf'
        base={'etc/init.d/rcS':b'rcs','usr/libexec/banana/update':b'u','usr/libexec/banana/update-duolite-rgds':b'd','unchanged':b'preserve'}
        head=[];data=b''
        for p,b in base.items():head.append(f'{p} R 123 755 0 0 {len(b)} {len(data)} 0\n'.encode());data+=b
        orig.write_bytes(b''.join(head)+s.MARK+data)
        changes={**{p:b'new-'+v for p,v in base.items() if p!='unchanged'},'etc/banana/internal-profile':s.PROFILE,'usr/libexec/banana/internal-boot/runtime_probe.py':b'python'}
        s.edit_pseudo(orig,new,changes); a,ao=s.pseudo_index(orig);b,bo=s.pseudo_index(new)
        self.assertEqual(a[b'unchanged'],b[b'unchanged']);self.assertEqual(new.read_bytes()[bo:bo+len(data)],data);s.verify_untouched(orig,new,changes)

if __name__=='__main__':unittest.main(verbosity=2)
