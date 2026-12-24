#!/usr/bin/env python3
"""Source/profile and diagnostic ELF fixtures; no target binaries executed."""
import re,runpy,subprocess,tempfile,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
F=runpy.run_path(str(ROOT/'buildroot/board/duolite/gpu-sa-development/finalize-elf-providers.py'))
class Scope(unittest.TestCase):
    def test_make_and_python_profile_match(self):
        mk=ROOT/'buildroot/package/libudev-zero/libudev-zero.mk'
        text=mk.read_text();chunk=text.split('LIBUDEV_ZERO_SEVEN_OWNER_FLAGS = ',1)[1].split('LIBUDEV_ZERO_SEVEN_OWNER_DENY = ',1)[0]
        self.assertEqual(set(re.findall(r'BR2_[A-Za-z0-9_]+',chunk)),F['REQUIRED'])
        deny_chunk=text.split('LIBUDEV_ZERO_SEVEN_OWNER_DENY = ',1)[1].split('ifeq',1)[0]
        self.assertEqual(set(re.findall(r'BR2_[A-Za-z0-9_]+',deny_chunk)),F['DENY'])
        flags=sorted(F['REQUIRED']); cfg='\n'.join(x+'=y' for x in flags)+'\n'
        self.assertTrue(F['selected'](cfg))
        self.assertFalse(F['selected'](cfg.replace('BR2_PACKAGE_EUDEV=y\n','')))
        self.assertFalse(F['selected'](cfg.replace('BR2_PACKAGE_BANANA_GBADS_PRIVATE_CANDIDATE_INSTALL=y\n','')))
        with self.assertRaises(ValueError):F['selected'](cfg+'BR2_PACKAGE_LINUX_FIRMWARE=y\n')
        # GNU make evaluates the actual package conditional, not a duplicate
        # fixture. generic-package expansion is intentionally absent here.
        script=f"include {mk}\nall:; @printf '%s|%s\\n' '$(LIBUDEV_ZERO_INSTALL_TARGET)' '$(LIBUDEV_ZERO_INSTALL_STAGING)'\n"
        def run(v):return subprocess.check_output(['make','--no-print-directory','-f','-','all',*[x+'=y' for x in v]],input=script,text=True).strip()
        self.assertEqual(run(flags),'NO|YES')
        for x in flags:self.assertEqual(run([y for y in flags if y!=x]),'|YES')
        for x in sorted(F['DENY']):
            self.assertEqual(run(flags+[x]),'|YES')
            with self.assertRaises(ValueError):F['selected'](cfg+x+'=y\n')
        self.assertEqual(run([]),'|YES')
    def test_exact_empty_tag_and_strict_rejections(self):
        good='Class: ELF64\nMachine: AArch64\nType: DYN\n0x0000000000000001 (NEEDED) Shared library: [libc.so.6]\n0x000000000000000e (SONAME) Library soname: [libfixture.so.1]\n'
        empty='0x000000000000001d (RUNPATH) Library runpath: []\n'
        p='usr/lib/libfixture.so.1.2.3';value=F['library_info'](good+empty,'libfixture.so.1',p)
        self.assertEqual(value,(['libc.so.6'],['libfixture.so.1'],True))
        self.assertEqual(F['library_info'](good,'libfixture.so.1',p),(value[0],value[1],False))
        for text in (good+empty+empty,good+empty.replace('[]','[$ORIGIN]'),good+empty.replace('[]','[/usr/lib]'),good+empty.replace('RUNPATH','RPATH'),good.replace('AArch64','x86-64')+empty,good.replace('libfixture.so.1','libother.so.1')+empty,good.replace('Type: DYN','Type: EXEC')+empty):
            self.assertRaises(ValueError,F['library_info'],text,'libfixture.so.1',p)
        self.assertEqual(len(F['EMPTY_RUNPATH_LIBS']),17)
        self.assertTrue(all(x.startswith('usr/lib/') and not any(c in x for c in '*?[') for x in F['EMPTY_RUNPATH_LIBS']))
    def test_actual_symbol_version_predicate(self):
        exported={'udev_new@@LIBUDEV_183','udev_hwdb_new@@LIBUDEV_196','udev_unref@LIBUDEV_183','udev_fixture'}
        for n in ('udev_new','udev_new@LIBUDEV_183','udev_hwdb_new@LIBUDEV_196','udev_unref@LIBUDEV_183','udev_fixture'):
            self.assertTrue(F['satisfies'](n,exported))
        for n in ('udev_new@LIBUDEV_196','udev_hwdb_new@LIBUDEV_183','udev_unref','udev_missing','udev_fixture@LIBUDEV_183'):
            self.assertFalse(F['satisfies'](n,exported))
    def test_exact_target_path_refuses_symlink(self):
        with tempfile.TemporaryDirectory() as d:
            target=Path(d).resolve();(target/'usr/lib').mkdir(parents=True)
            actual=target/'usr/lib/libfixture.so.1';actual.write_bytes(b'synthetic')
            self.assertEqual(F['exact_lib'](target,'usr/lib/libfixture.so.1'),actual)
            (target/'usr/lib/libalias.so').symlink_to(actual.name)
            self.assertRaises(ValueError,F['exact_lib'],target,'usr/lib/libalias.so')
if __name__=='__main__':unittest.main()
