import sys,subprocess,unittest,re
from audit import topology

class TestTopology(unittest.TestCase):
    def test_pair(self):
        self.assertEqual(sorted(map(topology,trees)),['retroid-duo','retroid-duo-lite-plus'])
    def test_malformed(self):
        for text in trees:
            for pattern,replacement in [
                ('SPK_L','SPK_R'),('awinic,sync-flag;',''),
                ('awinic,audio-channel = <0x01>','awinic,audio-channel = <0x00>'),
                ('aw883xx_acf.bin','wrong.bin'),('everest,es8326','everest,invalid'),
                ('ELIZA-RetroidPocket-I2S','unknown'),('Retroid Pocket Duo','Retroid Pocket Lite'),
                ('Primary MI2S Playback','Quaternary MI2S Playback'),
                ('Quaternary MI2S Playback','unknown')]:
                with self.subTest(change=pattern):
                    altered=text.replace(pattern,replacement,1)
                    self.assertNotEqual(text,altered)
                    with self.assertRaises(ValueError):topology(altered)
            altered=re.sub(r'(sound-dai = <)(0x[0-9a-f]+)( 0x00 )(0x[0-9a-f]+)( 0x00>;)'
                           ,r'\1\4\3\2\5',text)
            self.assertNotEqual(text,altered)
            with self.assertRaises(ValueError):topology(altered)
if __name__=='__main__':
    _,dtc,*paths=sys.argv
    trees=[subprocess.check_output([dtc,'-q','-I','dtb','-O','dts',p],text=True) for p in paths]
    unittest.main(argv=sys.argv[:1])
