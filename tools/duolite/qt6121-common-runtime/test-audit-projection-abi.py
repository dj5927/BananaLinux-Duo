# SPDX-License-Identifier: MIT
import importlib.util
from pathlib import Path
import unittest

spec = importlib.util.spec_from_file_location("qt_abi", Path(__file__).with_name("audit-projection-abi.py"))
M = importlib.util.module_from_spec(spec); spec.loader.exec_module(M)

TABLE = """
Symbol table '.dynsym' contains 10 entries:
   Num:    Value          Size Type    Bind   Vis      Ndx Name
     0: 0000000000000000     0 NOTYPE  LOCAL  DEFAULT  UND
     1: 0000000000000000     0 FUNC    GLOBAL DEFAULT  UND puts@GLIBC_2.17 (2)
     2: 0000000000001234  1024 FUNC    GLOBAL DEFAULT   12 legacy@@BANANA_1
     3: 0000000000004321    10 FUNC    WEAK   PROTECTED 12 optional@BANANA_0
     4: 0000000000004555    32 OBJECT  GLOBAL DEFAULT   14 state@@BANANA_1
     5: 0000000000000000     0 OBJECT  GLOBAL DEFAULT  ABS BANANA_1
     6: 0000000000000000     4 TLS     GLOBAL DEFAULT   15 tls_state
     7: 0000000000000000     4 OBJECT  GLOBAL HIDDEN    14 private
     8: 0000000000000000     8 OBJECT  LOCAL  DEFAULT   14 local
"""


class ABI(unittest.TestCase):
    def test_visible_defined_symbols_only_with_versions(self):
        self.assertEqual(set(M.exports(TABLE)), {"legacy@@BANANA_1", "optional@BANANA_0", "state@@BANANA_1", "tls_state"})

    def test_function_recompile_permitted_but_version_and_data_drift_refused(self):
        before=M.exports(TABLE)
        after=M.exports(TABLE.replace("  1024 FUNC","     1 FUNC"))
        self.assertEqual(M.differs(before,after), {"missing": [],"changed": {}})
        after=M.exports(TABLE.replace("legacy@@BANANA_1","legacy@@BANANA_2").replace("32 OBJECT","64 OBJECT"))
        result=M.differs(before,after)
        self.assertEqual(result["missing"],["legacy@@BANANA_1"])
        self.assertEqual(set(result["changed"]),{"state@@BANANA_1"})

    def test_ambiguity_refused(self):
        with self.assertRaises(ValueError):
            M.exports(TABLE + "\n    9: 0000000000012345    64 OBJECT GLOBAL DEFAULT 14 state@@BANANA_1\n")

    def test_protected_and_shared_sdl2_are_preserved(self):
        self.assertTrue(M.preserve("usr/lib/libc.so.6",{"protected_base_provider":True},["libc.so.6"]))
        self.assertTrue(M.preserve("usr/lib/libSDL2-2.0.so.0.3200.10",{"protected_base_provider":False},["libSDL2-2.0.so.0"]))
        self.assertFalse(M.preserve("usr/lib/libEGL.so.1.0.0",{"protected_base_provider":False},["libEGL.so.1"]))
        with self.assertRaises(ValueError):
            M.preserve("usr/bin/bananad",{"protected_base_provider":False},[])


if __name__ == "__main__": unittest.main()

