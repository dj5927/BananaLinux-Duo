"""Replay the private direct package suite with the two-field RGDS index."""
import runpy,sys,unittest
from pathlib import Path

def compact(row):
    return {**row,'assets':[{key:asset[key] for key in ('size','browser_download_url')} for asset in row['assets']]}

def main(directory):
    env=runpy.run_path(str(directory/'test-direct-prebuilt-root.py'))
    base=env['Tests']
    class Compact(base):
        def feed(self,m,md):
            return [compact(row) for row in super().feed(m,md)]
        def test_channel(self):
            select=env['f'].select_signed
            md,_=self.sign(self.m)
            beta,=self.feed(self.m,md)
            stable_tag=beta['tag_name'].split('-beta')[0]
            stable={**beta,'tag_name':stable_tag,'prerelease':False,
                    'assets':[{**a,'browser_download_url':a['browser_download_url'].replace(beta['tag_name'][1:],stable_tag[1:])} for a in beta['assets']]}
            for setting in ('on','off'):
                for rows in ([stable,beta],[beta,stable]):
                    self.assertEqual(select(rows,'duolite',self.current,setting)['tag'],stable_tag)
            self.assertEqual(select([beta],'duolite',self.current,'off')['state'],'none')
            for i in range(4):
                broken={**beta,'assets':beta['assets'][:i]+beta['assets'][i+1:]}
                self.assertEqual(select([broken],'duolite',self.current,'on')['state'],'none')
    suite=unittest.defaultTestLoader.loadTestsFromTestCase(Compact)
    if not unittest.TextTestRunner().run(suite).wasSuccessful():raise SystemExit(1)
if __name__=='__main__':main(Path(sys.argv[1]).resolve(strict=True))
