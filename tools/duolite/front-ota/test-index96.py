from pathlib import Path
import copy
import json
import runpy
import sys
import unittest
from index96 import build, load_policy

root = Path(sys.argv[1]).resolve()
policy = load_policy(root)
base = runpy.run_path(str(root/'test-direct-prebuilt-root.py'))['Tests']


class Index(base):
    def render(self,row,history=()):
        return build(policy,history,row,self.d,self.current,self.pk,self.pin,self.policy)

    def test_index(self):
        md, signature = self.sign(self.m)
        row = self.feed(self.m,md)[0]
        row.update(body='한글 업데이트 시험')
        sums = (self.m['archive']['sha256']+'  '+self.archive.name+'\n').encode()
        for item, payload in zip(row['assets'][1:],(sums,md,signature)):
            (self.d/item['name']).write_bytes(payload)
            item['size']=len(payload)
        rows=json.loads(self.render(row))
        self.assertEqual(rows[0]['body'],row['body'])
        self.assertTrue(all(set(a)=={'size','browser_download_url'} for a in rows[0]['assets']))
        self.assertEqual(policy.select_signed(rows,'duolite',self.current,'on')['tag'],row['tag_name'])
        self.assertEqual(policy.select_signed(rows,'duolite',self.current,'off')['state'],'none')
        with self.assertRaises(ValueError): self.render(row,rows)
        with self.assertRaises(ValueError): self.render(rows[0])
        for k, item in enumerate(row['assets']):
            broken=copy.deepcopy(row)
            broken['assets'].pop(k)
            with self.assertRaises(ValueError): self.render(broken)
            for field,value in [('state','new'),('size',0),('browser_download_url','https://example.invalid/x')]:
                broken=copy.deepcopy(row)
                broken['assets'][k][field]=value
                with self.assertRaises(ValueError): self.render(broken)
            path=self.d/item['name']
            data=path.read_bytes()
            path.write_bytes(bytes([data[0]^1])+data[1:])
            try:
                with self.assertRaises(ValueError): self.render(row)
            finally:
                path.write_bytes(data)


if not unittest.TextTestRunner().run(unittest.defaultTestLoader.loadTestsFromTestCase(Index)).wasSuccessful():
    raise SystemExit(1)
