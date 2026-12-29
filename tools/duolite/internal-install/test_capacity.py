#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
import unittest,uuid
from dataclasses import replace
import installer as i
import capacity_menu as m
import runtime_probe as r

class UniversalTests(unittest.TestCase):
    def stock(self,sectors,entries=88,userdata_number=87,start=28990464):
        p=tuple(i.Partition(k,i.BASIC,str(uuid.uuid4()),40+(k-1)*2,40+(k-1)*2+1,0,'fixture-'+str(k)) for k in range(1,userdata_number))
        p+=(i.Partition(userdata_number,i.BASIC,str(uuid.uuid4()),start,sectors-34,0,'userdata'),)
        return i.GPT(sectors,34,sectors-34,str(uuid.uuid4()),entries,p)
    def test_64_128_nominal_capacity_and_variable_stock_geometry(self):
        for g in (self.stock(122142720,start=28990464),self.stock(244285440),self.stock(250000000,entries=128,userdata_number=83,start=30000000)):
            options=m.choices(g);self.assertFalse(options['live_write_available']);self.assertEqual(options['device_capacity_bytes'],g.sectors*512)
            for n in options['candidate_sizes_gib']:
                plan=m.portable_plan(g,n);d=m.from_manifest(plan['layout']);self.assertEqual(d.partitions[:-5],g.partitions[:-1]);self.assertEqual(d.partitions[-5].start,g.partitions[-1].start);self.assertEqual(d.partitions[-5].id,g.partitions[-1].id)
                self.assertTrue(all(x.id not in {p.id for p in g.partitions} for x in d.partitions[-4:]));self.assertGreaterEqual(d.partitions[-1].sectors,i.MIN_DATA)
    def test_no_owner_ids_baked_in_two_identical_capacity_devices(self):
        a=self.stock(244285440);b=self.stock(244285440);x=m.portable_plan(a,32);y=m.portable_plan(b,32)
        self.assertNotEqual(x['source_fingerprint'],y['source_fingerprint']);self.assertNotEqual(x['staged_bls'],y['staged_bls']);self.assertEqual(x['capacity'],y['capacity'])
        self.assertEqual(m.from_manifest(x['layout']).partitions[-5].start,a.partitions[-1].start)
    def test_invalid_choice_and_unsupported_trailing(self):
        g=self.stock(122142720);c=m.choices(g)
        for n in (0,c['android_max_gib']+1):
            with self.assertRaises(i.Refusal):m.portable_plan(g,n)
        d=m.from_manifest(m.portable_plan(g,16)['layout'])
        with self.assertRaises(i.Refusal):m.choices(d)
    def test_internal_boot_parent_is_runtime_bound_not_fixed(self):
        g=m.from_manifest(m.portable_plan(self.stock(122142720),16)['layout']);boot,a,b,data=g.partitions[-4:]
        for parent in ('mmcblk0','mmcblk1','mmcblk3'):
            records=[dict(number=p.number,name=parent+'p'+str(p.number),parent=parent,dev='179:'+str(p.number),start=p.start,size=p.sectors,id=p.id,label=p.name,holders=False) for p in g.partitions]
            mi='30 1 179:'+str(a.number)+' / / ro - squashfs /dev/'+parent+'p'+str(a.number)+' ro\n'
            route=r.validate(g,compatible=i.COMPAT,kind='MMC',parent=parent,cmdline='root=PARTUUID='+a.id+' ro',records=records,mountinfo=mi,stage='before')
            self.assertEqual(route['data'],'/dev/'+parent+'p'+str(data.number));self.assertFalse(route['update_enabled'])

if __name__=='__main__':unittest.main(verbosity=2)
